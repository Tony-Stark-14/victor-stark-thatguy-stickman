#!/usr/bin/env python3
"""Generate a 1 fps time-labeled contact-sheet PNG from an MP4 video or frame folder."""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def load_label_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        str(Path(__file__).resolve().parent.parent / "assets" / "fonts" / "PatrickHand-Regular.ttf"),
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_contact_sheet(
    input_path: Path,
    output_png: Path,
    cols: int = 6,
    thumb_w: int = 320,
    thumb_h: int = 180,
    fps: float = 1.0,
) -> Path:
    """Create a grid PNG of frames sampled at 1 fps with M:SS timestamp labels."""
    temp_ctx = None
    if input_path.is_dir():
        frame_files = sorted(
            p for p in input_path.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
        )
    else:
        temp_ctx = tempfile.TemporaryDirectory(prefix="tgt_sheet_")
        tmp_dir = Path(temp_ctx.name)
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"fps={fps}",
            "-q:v",
            "2",
            str(tmp_dir / "f_%05d.jpg"),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg frame extraction failed:\n{proc.stderr}")
        frame_files = sorted(tmp_dir.glob("f_*.jpg"))

    try:
        if not frame_files:
            raise ValueError(f"No frames found from {input_path}")

        rows = (len(frame_files) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (18, 18, 18))
        draw = ImageDraw.Draw(sheet)
        font = load_label_font(16)

        for idx, fp in enumerate(frame_files):
            r, c = divmod(idx, cols)
            x0, y0 = c * thumb_w, r * thumb_h
            im = Image.open(fp).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0))
            secs = int(round(idx / fps))
            label = f"{secs // 60}:{secs % 60:02d}"
            draw.rectangle([x0 + 2, y0 + 2, x0 + 62, y0 + 24], fill=(0, 0, 0))
            draw.text((x0 + 6, y0 + 4), label, fill=(255, 255, 0), font=font)
            draw.rectangle([x0, y0, x0 + thumb_w - 1, y0 + thumb_h - 1], outline=(55, 55, 55), width=1)

        output_png.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(output_png, format="PNG")
        return output_png
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a 1 fps contact sheet with time labels.")
    parser.add_argument("input", type=Path, help="Input MP4 file or directory of frame images")
    parser.add_argument("-o", "--output", type=Path, default=Path("contact_sheet.png"), help="Output contact sheet PNG")
    parser.add_argument("--cols", type=int, default=6, help="Grid columns (default: 6)")
    parser.add_argument("--thumb-width", type=int, default=320, help="Thumbnail width (default: 320)")
    parser.add_argument("--thumb-height", type=int, default=180, help="Thumbnail height (default: 180)")
    args = parser.parse_args()

    out = build_contact_sheet(args.input, args.output, cols=args.cols, thumb_w=args.thumb_width, thumb_h=args.thumb_height)
    print(f"Saved contact sheet -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
