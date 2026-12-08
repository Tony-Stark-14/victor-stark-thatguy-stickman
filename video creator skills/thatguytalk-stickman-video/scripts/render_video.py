#!/usr/bin/env python3
"""Render resolved storyboard states + narration audio into a 1920x1080 30fps H.264 MP4."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

try:
    import soundfile as sf
except ImportError:
    sf = None

from resolve_storyboard import CANVAS_HEIGHT, CANVAS_WIDTH, SKILL_ROOT

ASSETS_DIR = SKILL_ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
HAND_FONT_PATH = FONTS_DIR / "PatrickHand-Regular.ttf"
EMPHASIS_FONT_PATH = FONTS_DIR / "Caveat-Regular.ttf"
FPS = 30


def get_audio_duration(audio_path: Path) -> float:
    """Return exact duration of WAV/audio file in seconds."""
    if audio_path.suffix.lower() == ".wav" and sf is not None:
        info = sf.info(str(audio_path))
        return float(info.duration)
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            text=True,
        )
        if out.strip():
            return float(out.strip())
    except (FileNotFoundError, subprocess.SubprocessError, ValueError):
        if audio_path.suffix.lower() != ".wav":
            raise
    if audio_path.suffix.lower() == ".wav":
        with wave.open(str(audio_path), "rb") as wf:
            rate = wf.getframerate()
            if rate > 0:
                return float(wf.getnframes()) / float(rate)
    raise RuntimeError(f"Could not determine audio duration for: {audio_path}")


def parse_viewbox(vb: str | None) -> tuple[float, float]:
    if not vb:
        return (200.0, 200.0)
    parts = [float(p) for p in vb.strip().split()]
    return (parts[2], parts[3])


def rasterize_svg(
    svg_path: Path,
    color_hex: str,
    scale: float,
    viewbox: str | None,
    svg_cache: dict[tuple, Image.Image],
    flip_x: bool = False,
) -> Image.Image:
    """Rasterize an SVG file at target scale and color with in-memory memoization."""
    vb_w, vb_h = parse_viewbox(viewbox)
    target_w = max(4, int(round(vb_w * scale)))
    target_h = max(4, int(round(vb_h * scale)))
    key = (str(svg_path), color_hex, target_w, target_h, bool(flip_x))
    if key in svg_cache:
        return svg_cache[key]

    raw_svg = svg_path.read_text(encoding="utf-8")
    # Inject color into root <svg style="color:...">
    if re.search(r'style="color:[^"]*"', raw_svg):
        tinted = re.sub(r'style="color:[^"]*"', f'style="color:{color_hex}"', raw_svg, count=1)
    else:
        tinted = raw_svg.replace("<svg ", f'<svg style="color:{color_hex}" ', 1)

    png_bytes = cairosvg.svg2png(
        bytestring=tinted.encode("utf-8"),
        output_width=target_w,
        output_height=target_h,
    )
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    if flip_x:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    svg_cache[key] = im
    return im


def _load_hand_font(font_kind: str, size: int) -> tuple[ImageFont.FreeTypeFont, float]:
    """Load handwritten font (PatrickHand or bold Caveat) and return (font, letter_spacing_px)."""
    if font_kind == "emphasis":
        font = ImageFont.truetype(str(EMPHASIS_FONT_PATH), max(14, size))
        try:
            font.set_variation_by_axes([700])
        except Exception:
            pass
        return font, 1.0
    font = ImageFont.truetype(str(HAND_FONT_PATH), max(12, size))
    return font, 1.6


def _measure_spaced_line(draw: ImageDraw.ImageDraw, line: str, font: ImageFont.FreeTypeFont, spacing: float) -> tuple[float, float]:
    """Measure width and height of a single line rendered with explicit letter spacing."""
    if not line:
        return 0.0, 0.0
    if spacing <= 0.0:
        b = draw.textbbox((0, 0), line, font=font)
        return float(b[2] - b[0]), float(b[3] - b[1])
    total_w = 0.0
    max_h = 0.0
    for idx, ch in enumerate(line):
        adv = float(draw.textlength(ch, font=font))
        total_w += adv + (spacing if idx < len(line) - 1 else 0.0)
        b = draw.textbbox((0, 0), ch, font=font)
        max_h = max(max_h, float(b[3] - b[1]))
    b_all = draw.textbbox((0, 0), line, font=font)
    return total_w, max(max_h, float(b_all[3] - b_all[1]))


def _draw_spaced_line(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    line: str,
    font: ImageFont.FreeTypeFont,
    color: str,
    spacing: float,
) -> None:
    """Render a line with slightly loose handwritten letter spacing."""
    if spacing <= 0.0:
        draw.text((x0, y0), line, fill=color, font=font)
        return
    cursor = x0
    for ch in line:
        draw.text((cursor, y0), ch, fill=color, font=font)
        cursor += float(draw.textlength(ch, font=font)) + spacing


def wrap_text_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_w: int,
    spacing: float = 0.0,
) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        candidate = f"{cur} {w}"
        lw, _ = _measure_spaced_line(draw, candidate, font, spacing)
        if lw <= max_w:
            cur = candidate
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def draw_text_element(canvas: Image.Image, el: dict) -> None:
    """Draw a handwritten text element (dialogue, bubble text, or bold Caveat emphasis) at (px, py)."""
    text = (el.get("text") or "").strip()
    if not text:
        return
    draw = ImageDraw.Draw(canvas)
    aid = el.get("asset", "dialogue_text")
    font_kind = el.get("font") or ("emphasis" if aid == "emphasis_text" else "handwriting")
    scale = float(el.get("scale", 1.0))

    if font_kind == "emphasis":
        size = int(round((el.get("font_size") or 78) * scale))
        font, spacing = _load_hand_font("emphasis", size)
        max_w = int(1150 * scale)
    elif aid == "bubble_text":
        size = int(round((el.get("font_size") or 34) * scale))
        font, spacing = _load_hand_font("handwriting", size)
        max_w = int(215 * scale)
    else:
        size = int(round((el.get("font_size") or 42) * scale))
        font, spacing = _load_hand_font("handwriting", size)
        max_w = int(380 * scale)

    lines = wrap_text_lines(draw, text, font, max_w, spacing=spacing)
    if not lines:
        return

    line_heights = []
    line_widths = []
    for ln in lines:
        lw, lh = _measure_spaced_line(draw, ln, font, spacing)
        line_widths.append(lw)
        line_heights.append(lh)
    line_gap = max(6, int(size * 0.22))
    total_h = sum(line_heights) + line_gap * (len(lines) - 1)

    cx = float(el["px"])
    cy = float(el["py"])
    y_cursor = cy - total_h / 2.0
    color = el.get("color", "#FFFFFF")
    align = el.get("align", "center")

    for ln, lw, lh in zip(lines, line_widths, line_heights):
        if align == "left":
            draw_x = cx
        elif align == "right":
            draw_x = cx - lw
        else:
            draw_x = cx - lw / 2.0
        _draw_spaced_line(draw, draw_x, y_cursor, ln, font, color, spacing)
        y_cursor += lh + line_gap


def state_hash(elements: list[dict]) -> str:
    """Canonical hash of visual elements so identical states share one rendered PNG."""
    sig = [
        (
            e.get("asset"),
            round(float(e.get("px", 0)), 1),
            round(float(e.get("py", 0)), 1),
            e.get("color"),
            round(float(e.get("scale", 1.0)), 3),
            e.get("text"),
            e.get("font"),
            e.get("font_size"),
            e.get("align", "center"),
            bool(e.get("flip_x", False)),
            int(e.get("z", 0)),
        )
        for e in elements
    ]
    return hashlib.sha1(json.dumps(sig, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def render_state_image(
    elements: list[dict],
    out_png: Path,
    svg_cache: dict[tuple, Image.Image],
) -> None:
    """Render one full 1920x1080 PNG state frame."""
    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0))
    for el in sorted(elements, key=lambda e: (int(e.get("z", 0)), str(e.get("element_id", "")))):
        if el.get("kind") == "text" or el.get("file") is None:
            draw_text_element(canvas, el)
            continue

        svg_path = ASSETS_DIR / el["file"]
        im = rasterize_svg(
            svg_path=svg_path,
            color_hex=el.get("color", "#FFFFFF"),
            scale=float(el.get("scale", 1.0)),
            viewbox=el.get("viewBox"),
            svg_cache=svg_cache,
            flip_x=bool(el.get("flip_x", False)),
        )
        anchor = el.get("anchor") or [0.5, 0.5]
        ax = float(el["px"]) - float(anchor[0]) * im.width
        ay = float(el["py"]) - float(anchor[1]) * im.height
        canvas.paste(im, (int(round(ax)), int(round(ay))), im)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, format="PNG")


def render_video(
    resolved_json: Path,
    audio_path: Path,
    output_mp4: Path,
    cache_dir: Path | None = None,
    burn_captions_srt: Path | None = None,
) -> dict:
    """Render resolved storyboard states and audio into 1920x1080 30fps H.264 MP4."""
    resolved = json.loads(resolved_json.read_text(encoding="utf-8"))
    states = resolved.get("states", [])
    if not states:
        raise ValueError("Resolved storyboard has zero states.")

    audio_dur = get_audio_duration(audio_path)
    total_frames = max(1, int(round(audio_dur * FPS)))

    temp_ctx = None
    if cache_dir is None:
        temp_ctx = tempfile.TemporaryDirectory(prefix="tgt_render_")
        work_dir = Path(temp_ctx.name)
    else:
        work_dir = cache_dir
        work_dir.mkdir(parents=True, exist_ok=True)

    try:
        svg_cache: dict[tuple, Image.Image] = {}
        state_pngs: list[tuple[Path, int]] = []
        unique_rendered = 0

        # Allocate exact integer frame counts summing to total_frames
        assigned_frames = 0
        for idx, st in enumerate(states):
            start_f = int(round(float(st["start"]) * FPS)) if idx > 0 else 0
            if idx == len(states) - 1:
                n_frames = max(1, total_frames - assigned_frames)
            else:
                end_f = int(round(float(st["end"]) * FPS))
                n_frames = max(1, end_f - assigned_frames)
                # Ensure remaining states have at least 1 frame each
                rem_states = len(states) - 1 - idx
                max_avail = total_frames - assigned_frames - rem_states
                if max_avail >= 1:
                    n_frames = min(n_frames, max_avail)
            assigned_frames += n_frames

            h = state_hash(st["elements"])
            png_path = work_dir / f"state_{h}.png"
            if not png_path.exists():
                render_state_image(st["elements"], png_path, svg_cache)
                unique_rendered += 1
            state_pngs.append((png_path, n_frames))

        concat_path = work_dir / "frames_concat.txt"
        concat_lines: list[str] = []
        for png_path, n_frames in state_pngs:
            dur = n_frames / float(FPS)
            escaped = str(png_path.resolve()).replace("'", "'\\''")
            concat_lines.append(f"file '{escaped}'")
            concat_lines.append(f"duration {dur:.6f}")
        # ffmpeg concat demuxer requires the last file repeated without duration
        last_escaped = str(state_pngs[-1][0].resolve()).replace("'", "'\\''")
        concat_lines.append(f"file '{last_escaped}'")
        concat_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-i",
            str(audio_path.resolve()),
        ]
        if burn_captions_srt is not None:
            srt_esc = str(burn_captions_srt.resolve()).replace(":", "\\:").replace("'", "\\'")
            cmd.extend(
                [
                    "-vf",
                    f"subtitles='{srt_esc}':force_style='FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,MarginV=36'",
                ]
            )
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-r",
                str(FPS),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                "-shortest",
                str(output_mp4),
            ]
        )

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg failed (exit {proc.returncode}):\n{proc.stderr}")

        return {
            "output_mp4": str(output_mp4),
            "states_total": len(states),
            "unique_states_rendered": unique_rendered,
            "total_frames": assigned_frames,
            "audio_duration": round(audio_dur, 4),
            "target_video_duration": round(assigned_frames / FPS, 4),
        }
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


def main() -> int:
    parser = argparse.ArgumentParser(description="Render resolved storyboard to 1920x1080 30fps MP4.")
    parser.add_argument("resolved_json", type=Path, help="Input storyboard_resolved.json")
    parser.add_argument("audio", type=Path, help="Input narration WAV/audio file")
    parser.add_argument("-o", "--output", type=Path, default=Path("final.mp4"), help="Output MP4 path")
    parser.add_argument("--cache-dir", type=Path, default=None, help="Optional persistent state cache directory")
    parser.add_argument("--burn-captions", type=Path, default=None, help="Optional SRT file to burn into the video")
    args = parser.parse_args()

    res = render_video(
        resolved_json=args.resolved_json,
        audio_path=args.audio,
        output_mp4=args.output,
        cache_dir=args.cache_dir,
        burn_captions_srt=args.burn_captions,
    )
    print(
        f"Rendered {res['states_total']} states ({res['unique_states_rendered']} unique PNGs, "
        f"{res['total_frames']} frames = {res['target_video_duration']:.2f}s vs audio {res['audio_duration']:.2f}s) -> {res['output_mp4']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
