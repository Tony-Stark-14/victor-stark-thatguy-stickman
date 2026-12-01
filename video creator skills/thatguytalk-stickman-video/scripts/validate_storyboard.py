#!/usr/bin/env python3
"""Hard QA gate for resolved storyboard JSON. Exits non-zero on any violation."""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from render_video import _load_hand_font, _measure_spaced_line, wrap_text_lines
from resolve_storyboard import COLORS, DEFAULT_MANIFEST, LAYOUT_SLOTS, SKILL_ROOT, load_manifest

ASSETS_DIR = SKILL_ROOT / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
REQUIRED_FONTS = ("PatrickHand-Regular.ttf", "Caveat-Regular.ttf")
FORBIDDEN_SANS_NAMES = ("poppins", "inter", "arial", "helvetica", "roboto")
CORE_STRUCTURAL_SVG_ASSETS = {
    "x_mark_small",
    "x_mark_large",
    "checkmark",
    "stress_ticks",
    "sight_lines_fan",
    "thought_bubble",
    "thought_cloud",
    "arrow_single_right",
    "arrow_dashed_right",
    "arrow_pair_horizontal",
    "arrow_curved_dashed",
    "arrow_branching_one",
    "arrow_branching_two",
    "arrow_branching_three",
    "speed_lines",
}

# Strict semantic color constraints
MUST_BE_RED = {
    "x_mark_small",
    "x_mark_large",
    "arrows_down_red",
    "stress_ticks",
    "fine_wordart",
    "conversation_badge_red",
    "label_topic",
}
MUST_BE_GREEN = {
    "checkmark",
    "conversation_badge_green",
    "lightning_bolts_up",
    "label_energy",
}
MUST_BE_YELLOW = {"starburst_questions"}
FORBID_BLUE_ON = MUST_BE_RED | MUST_BE_GREEN | MUST_BE_YELLOW
CLOSEUP_ASSETS = {
    "char_closeup_thinking",
    "char_closeup_neutral",
    "char_closeup_smile",
    "char_closeup_beaming",
    "char_closeup_worried",
}

_DUMMY_IMG = Image.new("RGB", (1920, 1080), (0, 0, 0))
_DUMMY_DRAW = ImageDraw.Draw(_DUMMY_IMG)


def _parse_vb(vb: str | None) -> tuple[float, float]:
    if not vb:
        return (200.0, 200.0)
    parts = [float(p) for p in vb.strip().split()]
    return (parts[2], parts[3])


def _get_svg_ink_rel_bbox(
    rel_file: str,
    viewbox: str | None,
    scale: float,
    flip_x: bool,
    ink_cache: dict[tuple, tuple[int, int, int, int, int, int]],
) -> tuple[int, int, int, int, int, int]:
    """Return (ink_x0, ink_y0, ink_x1, ink_y1, target_w, target_h) for a rasterized SVG."""
    vb_w, vb_h = _parse_vb(viewbox)
    tw = max(4, int(round(vb_w * scale)))
    th = max(4, int(round(vb_h * scale)))
    key = (rel_file, tw, th, bool(flip_x))
    if key in ink_cache:
        return ink_cache[key]

    svg_path = ASSETS_DIR / rel_file
    png_bytes = cairosvg.svg2png(
        bytestring=svg_path.read_bytes(),
        output_width=tw,
        output_height=th,
    )
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    if flip_x:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    bb = im.getbbox() or (0, 0, tw, th)
    res = (bb[0], bb[1], bb[2], bb[3], tw, th)
    ink_cache[key] = res
    return res


def compute_element_bbox(
    el: dict,
    ink_cache: dict[tuple, tuple[int, int, int, int, int, int]],
) -> tuple[float, float, float, float] | None:
    """Compute exact 1920x1080 pixel bounding box (x0, y0, x1, y1) for an element."""
    if el.get("kind") == "text" or el.get("file") is None:
        text = (el.get("text") or "").strip()
        if not text:
            return None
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

        lines = wrap_text_lines(_DUMMY_DRAW, text, font, max_w, spacing=spacing)
        if not lines:
            return None
        lws, lhs = [], []
        for ln in lines:
            lw, lh = _measure_spaced_line(_DUMMY_DRAW, ln, font, spacing)
            lws.append(lw)
            lhs.append(lh)
        line_gap = max(6, int(size * 0.22))
        total_h = sum(lhs) + line_gap * (len(lines) - 1)
        cx, cy = float(el["px"]), float(el["py"])
        y0 = cy - total_h / 2.0
        align = el.get("align", "center")
        max_lw = max(lws)
        if align == "left":
            x0, x1 = cx, cx + max_lw
        elif align == "right":
            x0, x1 = cx - max_lw, cx
        else:
            x0, x1 = cx - max_lw / 2.0, cx + max_lw / 2.0
        return (x0, y0, x1, y0 + total_h)

    rel_file = el.get("file")
    if not rel_file or not (ASSETS_DIR / rel_file).exists():
        return None
    ix0, iy0, ix1, iy1, tw, th = _get_svg_ink_rel_bbox(
        rel_file=rel_file,
        viewbox=el.get("viewBox"),
        scale=float(el.get("scale", 1.0)),
        flip_x=bool(el.get("flip_x", False)),
        ink_cache=ink_cache,
    )
    anchor = el.get("anchor") or [0.5, 0.5]
    ax = float(el["px"]) - float(anchor[0]) * tw
    ay = float(el["py"]) - float(anchor[1]) * th
    return (ax + ix0, ay + iy0, ax + ix1, ay + iy1)


def _boxes_intersect(b1: tuple[float, float, float, float], b2: tuple[float, float, float, float], pad: float = 4.0) -> bool:
    """True if two boxes overlap by more than `pad` pixels in both X and Y."""
    ox = min(b1[2], b2[2]) - max(b1[0], b2[0])
    oy = min(b1[3], b2[3]) - max(b1[1], b2[1])
    return ox > pad and oy > pad


def _is_paired_overlay(
    a: dict,
    b: dict,
    ba: tuple[float, float, float, float],
    bb: tuple[float, float, float, float],
    all_elements: list[dict],
) -> tuple[bool, str | None]:
    """Return (exempt, optional_violation_reason) for intentional paired overlays."""
    aa, ab = a.get("asset", ""), b.get("asset", "")
    za, zb = int(a.get("z", 0)), int(b.get("z", 0))

    # Full-canvas backgrounds & aura rings
    if aa == "scattered_hearts" or ab == "scattered_hearts":
        return (True, None)
    if (aa == "aura_rings" and a.get("slot") == "right_aura") or (ab == "aura_rings" and b.get("slot") == "right_aura"):
        return (True, None)

    # Container + interior text/prop
    for cont, inner, b_cont, b_in in ((a, b, ba, bb), (b, a, bb, ba)):
        if cont.get("asset") == "thought_bubble" and inner.get("asset") == "bubble_text" and int(inner.get("z", 0)) >= 15:
            return (True, None)
        if cont.get("asset") == "thought_cloud" and inner.get("slot") == "cloud_interior" and int(inner.get("z", 0)) >= 15:
            return (True, None)

    # Stress ticks intentionally surround their OWN character's head, not unrelated props/clocks/speakers
    for ticks_el, other_el in ((a, b), (b, a)):
        if ticks_el.get("asset") == "stress_ticks" and other_el.get("kind") == "character":
            if abs(float(ticks_el["px"]) - float(other_el["px"])) < 35.0:
                return (True, None)

    # Sparkles centered as halo around non-character, non-crowd hero props
    for spk, other in ((a, b), (b, a)):
        if spk.get("asset") == "sparkles_four" and other.get("kind") != "character":
            if math.hypot(float(spk["px"]) - float(other["px"]), float(spk["py"]) - float(other["py"])) < 20.0:
                return (True, None)

    # Radial burst hollow ring around circular badge/icon
    for burst, other, b_other in ((a, b, bb), (b, a, ba)):
        if burst.get("asset") == "radial_burst" and other.get("asset") in {"conversation_badge_red", "conversation_badge_green"}:
            if math.hypot(float(burst["px"]) - float(other["px"]), float(burst["py"]) - float(other["py"])) < 20.0:
                inner_r = 50.0 * float(burst.get("scale", 1.0))
                other_r = max(b_other[2] - b_other[0], b_other[3] - b_other[1]) / 2.0
                if inner_r >= other_r + 6.0:
                    return (True, None)
                return (
                    False,
                    f"radial_burst (inner r={inner_r:.0f}px) cuts through {other.get('asset')} (r={other_r:.0f}px)",
                )

    # Negation X overlay (exempt ONLY with its single closest centered target, never red-on-red or oversized over bubble_text)
    for xm, target, b_tgt in ((a, b, bb), (b, a, ba)):
        if xm.get("asset") in {"x_mark_small", "x_mark_large"} and int(xm.get("z", 0)) >= 20:
            dx = abs(float(xm["px"]) - float(target["px"]))
            dy = abs(float(xm["py"]) - float(target["py"]))
            tgt_w = max(0.0, b_tgt[2] - b_tgt[0])
            # Allow large X spanning a vertical list stack centered on hero_col_mid / hero_center
            is_list_x = xm.get("asset") == "x_mark_large" and str(target.get("slot", "")).startswith("hero_col_")
            if (dx <= max(35.0, 0.25 * tgt_w) and dy <= 35.0) or is_list_x:
                if target.get("asset") == "bubble_text":
                    return (False, "x_mark overlaps bubble_text inside thought_bubble (hurts legibility)")
                if target.get("color_name") == "red" and target.get("kind") != "character":
                    return (False, f"low-contrast red {xm.get('asset')} over red '{target.get('asset')}'")
                # Verify it isn't actually intended for a closer non-character prop while hitting a character
                if target.get("kind") == "character":
                    closer_prop = any(
                        other is not xm
                        and other.get("kind") != "character"
                        and other.get("asset") not in {"x_mark_small", "x_mark_large"}
                        and math.hypot(float(xm["px"]) - float(other["px"]), float(xm["py"]) - float(other["py"])) <= 45.0
                        for other in all_elements
                    )
                    if closer_prop:
                        return (False, None)
                return (True, None)

    return (False, None)


def _check_list_layout(bid: str, elements: list[dict]) -> list[str]:
    """Enforce shared x alignment and uniform vertical spacing on stacked list text elements."""
    errs: list[str] = []
    list_els = [
        el
        for el in elements
        if (el.get("kind") == "text" or el.get("file") is None)
        and (
            str(el.get("slot", "")).startswith("hero_list_")
            or str(el.get("slot", "")).startswith("hero_col_")
        )
    ]
    if len(list_els) < 2:
        return errs

    xs = [float(el["px"]) for el in list_els]
    if max(xs) - min(xs) > 2.5:
        errs.append(f"[{bid}] Stacked list text labels are not horizontally aligned (px span: {min(xs):.1f}..{max(xs):.1f})")

    non_left = [el.get("element_id") for el in list_els if el.get("align", "center") != "left"]
    if non_left:
        errs.append(f"[{bid}] Stacked list items {non_left} should use align='left' for clean vertical alignment")

    if len(list_els) >= 3:
        ys = sorted(float(el["py"]) for el in list_els)
        diffs = [round(ys[i + 1] - ys[i], 1) for i in range(len(ys) - 1)]
        if max(diffs) - min(diffs) > 4.0:
            errs.append(f"[{bid}] Stacked list vertical spacing is uneven (dy={diffs})")
    return errs


def validate(
    resolved: dict,
    manifest_path: Path = DEFAULT_MANIFEST,
    words_data: dict | None = None,
    max_beat_duration: float = 2.0,
    max_non_char_elements: int = 5,
    max_dialogue_words: int = 6,
    check_collisions: bool = True,
    check_list_alignment: bool = True,
    max_non_core_uses: int = 3,
    check_handwritten_fonts: bool = True,
) -> list[str]:
    """Run all hard validation checks and return a list of failure messages."""
    errors: list[str] = []
    manifest = load_manifest(manifest_path)
    by_id = manifest["by_id"]
    ink_cache: dict[tuple, tuple[int, int, int, int, int, int]] = {}

    # 1. Check required handwritten fonts exist, load cleanly, and audit render_video.py for sans-serif fonts
    for fname in REQUIRED_FONTS:
        fpath = FONTS_DIR / fname
        if not fpath.exists():
            errors.append(f"Missing required font file: {fpath}")
        else:
            try:
                f = ImageFont.truetype(str(fpath), 36)
                if "Caveat" in fname:
                    f.set_variation_by_axes([700])
            except Exception as exc:
                errors.append(f"Unreadable font file {fpath}: {exc}")

    if check_handwritten_fonts:
        render_py = (SKILL_ROOT / "scripts" / "render_video.py").read_text(encoding="utf-8").lower()
        for bad_font in FORBIDDEN_SANS_NAMES:
            if bad_font in render_py:
                errors.append(f"Font audit violation: forbidden sans-serif font '{bad_font}' referenced in render_video.py")

    states = resolved.get("states", [])
    if not states:
        errors.append("Storyboard contains zero states.")
        return errors

    meta = resolved.get("meta", {})
    audio_duration = (
        float(words_data["duration_seconds"])
        if words_data and words_data.get("duration_seconds")
        else float(meta.get("audio_duration", states[-1]["end"]))
    )

    # 2. Beat continuity, duration <= 2.0s, no gaps/overlaps, full audio coverage
    if float(states[0]["start"]) > 0.05:
        errors.append(f"First beat starts at {states[0]['start']}s (> 0.05s); missing coverage at start.")

    icon_uses: dict[str, int] = {}
    prev_active_icons: set[tuple[str, str]] = set()

    for i, st in enumerate(states):
        bid = st.get("beat_id", f"index_{i}")
        s, e = float(st["start"]), float(st["end"])
        dur = round(e - s, 4)
        if dur <= 0:
            errors.append(f"[{bid}] Non-positive duration: {s} -> {e} ({dur}s)")
        if dur > max_beat_duration + 1e-4:
            errors.append(f"[{bid}] Duration {dur:.3f}s exceeds max {max_beat_duration:.2f}s ({s} -> {e})")

        if i > 0:
            prev_end = float(states[i - 1]["end"])
            gap = round(s - prev_end, 4)
            if abs(gap) > 0.02:
                kind = "gap" if gap > 0 else "overlap"
                errors.append(f"[{bid}] Timeline {kind} of {abs(gap):.3f}s between {states[i-1]['beat_id']} ({prev_end}) and {bid} ({s})")

        layout = st.get("layout", "")
        if layout not in LAYOUT_SLOTS:
            errors.append(f"[{bid}] Unknown layout '{layout}'")

        elements = st.get("elements", [])
        non_char_count = sum(1 for el in elements if el.get("kind") != "character")
        if non_char_count > max_non_char_elements:
            errors.append(f"[{bid}] Too many non-character elements: {non_char_count} > cap {max_non_char_elements}")

        cur_active_icons: set[tuple[str, str]] = set()
        for el in elements:
            eid = el.get("element_id", "?")
            aid = el.get("asset", "")
            if aid in by_id and el.get("kind") not in ("character", "text") and aid not in CORE_STRUCTURAL_SVG_ASSETS:
                key = (eid, aid)
                cur_active_icons.add(key)
                if key not in prev_active_icons:
                    icon_uses[aid] = icon_uses.get(aid, 0) + 1
            if check_handwritten_fonts and el.get("font") not in (None, "handwriting", "emphasis"):
                errors.append(f"[{bid}/{eid}] Non-handwritten font style '{el.get('font')}' is forbidden")
            if aid not in by_id:
                errors.append(f"[{bid}/{eid}] Unknown asset id '{aid}'")
                continue

            asset_meta = by_id[aid]
            color_name = el.get("color_name", "white")
            allowed = asset_meta.get("allowed_colors", [])
            if color_name not in allowed:
                errors.append(f"[{bid}/{eid}] Color '{color_name}' not allowed for '{aid}' (allowed: {allowed})")

            # Color-semantics rules
            if aid in MUST_BE_RED and color_name != "red":
                errors.append(f"[{bid}/{eid}] Color-semantics violation: negation/stress asset '{aid}' must be 'red', got '{color_name}'")
            if aid in MUST_BE_GREEN and color_name != "green":
                errors.append(f"[{bid}/{eid}] Color-semantics violation: positive asset '{aid}' must be 'green', got '{color_name}'")
            if aid in MUST_BE_YELLOW and color_name != "yellow":
                errors.append(f"[{bid}/{eid}] Color-semantics violation: starburst '{aid}' must be 'yellow', got '{color_name}'")
            if aid in FORBID_BLUE_ON and color_name == "blue":
                errors.append(f"[{bid}/{eid}] Color-semantics violation: 'blue' forbidden on '{aid}'")

            # Bounds & layout anchor checks
            x, y = float(el.get("x", -1)), float(el.get("y", -1))
            max_y = 1.02 if aid in CLOSEUP_ASSETS else 0.97
            min_y = 0.03
            if not (0.03 <= x <= 0.97 and min_y <= y <= max_y):
                errors.append(f"[{bid}/{eid}] Element out of canvas bounds: ({x}, {y})")

            if not el.get("slot_known", False) and not el.get("has_explicit_offset", False):
                errors.append(
                    f"[{bid}/{eid}] Slot '{el.get('slot')}' not in layout '{layout}' and no explicit offset provided"
                )

            # Text dialogue length check
            if aid in ("dialogue_text", "bubble_text"):
                txt = (el.get("text") or "").strip()
                if not txt:
                    errors.append(f"[{bid}/{eid}] Text element '{aid}' has empty text")
                else:
                    nwords = len(txt.split())
                    if nwords > max_dialogue_words:
                        errors.append(
                            f"[{bid}/{eid}] Dialogue/bubble text '{txt}' has {nwords} words (> limit {max_dialogue_words})"
                        )
            elif aid == "emphasis_text" and not (el.get("text") or "").strip():
                errors.append(f"[{bid}/{eid}] Emphasis text element has empty text")

        # Bounding-box collision guardrail
        if check_collisions and len(elements) >= 2:
            bboxes: list[tuple[dict, tuple[float, float, float, float]]] = []
            for el in elements:
                bb = compute_element_bbox(el, ink_cache)
                if bb is not None:
                    bboxes.append((el, bb))
            for idx_a in range(len(bboxes)):
                el_a, bb_a = bboxes[idx_a]
                for idx_b in range(idx_a + 1, len(bboxes)):
                    el_b, bb_b = bboxes[idx_b]
                    if not _boxes_intersect(bb_a, bb_b, pad=4.0):
                        continue
                    exempt, reason = _is_paired_overlay(el_a, el_b, bb_a, bb_b, elements)
                    if not exempt:
                        detail = f" ({reason})" if reason else ""
                        errors.append(
                            f"[{bid}] Bounding-box collision between '{el_a.get('element_id')}' ({el_a.get('asset')}) "
                            f"and '{el_b.get('element_id')}' ({el_b.get('asset')}){detail}"
                        )

        # List layout guardrail
        if check_list_alignment:
            errors.extend(_check_list_layout(bid, elements))
        prev_active_icons = cur_active_icons

    # Hard asset reuse cap across distinct scene appearances
    if max_non_core_uses > 0:
        for aid, count in sorted(icon_uses.items()):
            if count > max_non_core_uses:
                errors.append(
                    f"Asset reuse cap exceeded: '{aid}' appeared in {count} distinct scenes (> limit {max_non_core_uses})"
                )

    if abs(float(states[-1]["end"]) - audio_duration) > 0.10 and float(states[-1]["end"]) < audio_duration - 0.04:
        errors.append(
            f"Storyboard ends at {states[-1]['end']}s, short of audio duration {audio_duration:.3f}s"
        )

    # 3. Every narrated word covered by a beat
    if words_data:
        words = words_data.get("words", [])
        for w in words:
            ws, we = float(w["start"]), float(w["end"])
            mid = (ws + we) / 2.0
            covered = any(float(st["start"]) - 0.05 <= mid <= float(st["end"]) + 0.05 for st in states)
            if not covered:
                errors.append(f"Narrated word '{w['text']}' ({ws:.2f}-{we:.2f}s) not covered by any beat")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate resolved storyboard JSON against hard quality rules.")
    parser.add_argument("resolved_json", type=Path, help="Input storyboard_resolved.json")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to assets/manifest.json")
    parser.add_argument("--words", type=Path, default=None, help="Optional words.json for word coverage check")
    parser.add_argument("--max-beat-duration", type=float, default=2.0, help="Max beat duration in seconds (default: 2.0)")
    parser.add_argument("--max-non-char", type=int, default=5, help="Max non-character elements per beat (default: 5)")
    parser.add_argument("--max-dialogue-words", type=int, default=6, help="Max words in dialogue/bubble text (default: 6)")
    args = parser.parse_args()

    resolved = json.loads(args.resolved_json.read_text(encoding="utf-8"))
    words_data = json.loads(args.words.read_text(encoding="utf-8")) if args.words else None

    errors = validate(
        resolved=resolved,
        manifest_path=args.manifest,
        words_data=words_data,
        max_beat_duration=args.max_beat_duration,
        max_non_char_elements=args.max_non_char,
        max_dialogue_words=args.max_dialogue_words,
    )
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"VALIDATION PASSED: {len(resolved['states'])} states, 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
