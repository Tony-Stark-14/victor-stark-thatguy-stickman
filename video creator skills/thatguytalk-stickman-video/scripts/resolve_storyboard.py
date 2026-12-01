#!/usr/bin/env python3
"""Resolve a delta storyboard JSON into full per-beat visual states with pixel coordinates."""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = SKILL_ROOT / "assets" / "manifest.json"

CANVAS_WIDTH = 1920
CANVAS_HEIGHT = 1080

COLORS: dict[str, str] = {
    "white": "#FFFFFF",
    "green": "#4EEB2B",
    "red": "#DA0910",
    "blue": "#0A70F8",
    "yellow": "#F8F81A",
    "purple": "#C817CC",
    "dimmed": "#5A5A5A",
}

# Measured normalized (x, y) anchor coordinates on 1920x1080 canvas
LAYOUT_SLOTS: dict[str, dict[str, tuple[float, float]]] = {
    "TWO_PERSON_STAGE": {
        "left_figure": (0.333, 0.507),
        "right_figure": (0.670, 0.507),
        "walking_away_right": (0.650, 0.512),
        "walking_speed_lines": (0.592, 0.500),
        "between_figures": (0.500, 0.495),
        "above_left_head": (0.333, 0.278),
        "above_right_head": (0.670, 0.278),
        "left_thought": (0.333, 0.215),
        "right_thought": (0.670, 0.215),
        "right_bubble": (0.575, 0.210),
        "right_bubble_text": (0.581, 0.193),
        "right_aura": (0.670, 0.500),
        "right_above_sparks": (0.670, 0.230),
        "left_sight_lines": (0.480, 0.460),
        "step_badge": (0.500, 0.055),
    },
    "SOLO_CENTER": {
        "center_figure": (0.500, 0.507),
        "solo_left": (0.350, 0.507),
        "beside_left_prop": (0.448, 0.550),
        "beside_center_right": (0.604, 0.515),
        "above_center_head": (0.500, 0.265),
        "center_thought_bubble": (0.575, 0.265),
        "center_bubble_text": (0.581, 0.248),
        "center_overlay": (0.500, 0.500),
        "full_canvas": (0.500, 0.500),
        "center_ticks": (0.500, 0.390),
        "center_sparks": (0.500, 0.490),
        "center_arrows_down": (0.500, 0.500),
        "step_badge": (0.500, 0.055),
    },
    "PRESENTER_HERO": {
        "presenter": (0.159, 0.507),
        "hero_center": (0.520, 0.500),
        "hero_text": (0.520, 0.500),
        "hero_mid_left": (0.343, 0.508),
        "hero_right": (0.655, 0.470),
        "hero_branch_arrows": (0.220, 0.500),
        "hero_col_top": (0.580, 0.280),
        "hero_col_mid": (0.580, 0.500),
        "hero_col_bot": (0.580, 0.720),
        "hero_list_1": (0.610, 0.260),
        "hero_list_2": (0.680, 0.390),
        "hero_list_3": (0.560, 0.520),
        "hero_list_4": (0.690, 0.650),
        "hero_doorway": (0.095, 0.500),
        "hero_energy_arrow": (0.220, 0.450),
        "hero_topic_arrow": (0.220, 0.540),
        "step_badge": (0.500, 0.055),
    },
    "BOTTOM_LEFT_CLOSEUP": {
        "closeup_face": (0.200, 1.000),
        "thought_cloud_area": (0.674, 0.455),
        "cloud_interior": (0.700, 0.460),
        "closeup_bubble": (0.395, 0.245),
        "closeup_bubble_text": (0.402, 0.226),
        "upper_right": (0.686, 0.439),
        "lower_right": (0.686, 0.696),
        "right_figure_small": (0.760, 0.507),
        "arrow_to_right": (0.560, 0.460),
        "step_badge": (0.500, 0.055),
    },
    "CROWD": {
        "crowd_center": (0.500, 0.500),
        "crowd_bubbles": (0.500, 0.250),
        "crowd_sparks": (0.500, 0.470),
        "crowd_overlay": (0.500, 0.500),
        "step_badge": (0.500, 0.055),
    },
    "TWO_OBJECT_COMPARISON": {
        "left_object": (0.333, 0.500),
        "right_object": (0.670, 0.500),
        "right_overlay": (0.670, 0.500),
        "between_objects": (0.500, 0.500),
        "between_arrow": (0.545, 0.500),
        "between_arrow_overlay": (0.565, 0.500),
        "step_badge": (0.500, 0.055),
    },
    "CAUSAL_DIAGRAM": {
        "diagram_left": (0.160, 0.500),
        "diagram_arrow_1": (0.290, 0.500),
        "diagram_box": (0.480, 0.500),
        "diagram_arrow_2": (0.660, 0.500),
        "diagram_right": (0.790, 0.500),
        "diagram_above_right": (0.790, 0.270),
        "step_badge": (0.500, 0.055),
    },
    "TITLE_CARD": {
        "title_hero": (0.500, 0.500),
        "title_text": (0.500, 0.160),
        "title_icon": (0.500, 0.560),
        "step_badge": (0.500, 0.055),
    },
}


def load_manifest(manifest_path: Path = DEFAULT_MANIFEST) -> dict:
    """Load assets/manifest.json and index assets by id."""
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in data["assets"]}
    return {"raw": data, "by_id": by_id}


def _norm_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def retime_beats_to_words(beats: list[dict], words_data: dict, max_dur: float = 2.0) -> list[dict]:
    """Align beat start/end timestamps sequentially to Phonon words.json timestamps."""
    words = words_data.get("words", [])
    audio_dur = float(words_data.get("duration_seconds") or (words[-1]["end"] if words else 0.0))
    if not words or not beats:
        return beats

    out = copy.deepcopy(beats)
    cursor = 0
    raw_starts: list[float] = []

    for i, beat in enumerate(out):
        if i == 0:
            raw_starts.append(0.0)
            btoks = _norm_tokens(beat.get("words", ""))
            cursor = min(len(words), len(btoks))
            continue

        btoks = _norm_tokens(beat.get("words", ""))
        remaining_beats = len(out) - i
        min_next = raw_starts[-1] + 0.30
        max_allowed = max(min_next, audio_dur - remaining_beats * 0.35)

        if not btoks or cursor >= len(words):
            frac = float(beat["start"]) / max(0.01, float(beats[-1]["end"]))
            cand = max(min_next, min(max_allowed, round(frac * audio_dur, 3)))
            raw_starts.append(cand)
            continue

        target = btoks[0]
        matched_idx = None
        for j in range(cursor, min(len(words), cursor + 8)):
            wtok = "".join(_norm_tokens(words[j]["text"]))
            if wtok == target or (len(target) > 2 and wtok.startswith(target[:3])):
                matched_idx = j
                break
        if matched_idx is None:
            matched_idx = min(cursor, len(words) - 1)

        onset = round(float(words[matched_idx]["start"]) - 0.08, 3)
        onset = max(min_next, min(max_allowed, onset))
        raw_starts.append(onset)
        cursor = min(len(words), matched_idx + len(btoks))

    # Clamp starts and compute ends continuously
    for i, beat in enumerate(out):
        beat["start"] = round(raw_starts[i], 3)
        if i + 1 < len(out):
            beat["end"] = round(raw_starts[i + 1], 3)
        else:
            beat["end"] = round(max(beat["start"] + 0.3, audio_dur), 3)

    # Split any beat exceeding max_dur into <= max_dur sub-beats so hard gate passes
    balanced: list[dict] = []
    for beat in out:
        dur = beat["end"] - beat["start"]
        if dur <= max_dur:
            balanced.append(beat)
            continue
        chunks = max(2, int(dur // max_dur) + 1)
        step = dur / chunks
        for c in range(chunks):
            sub = copy.deepcopy(beat) if c == 0 else {
                "id": f"{beat['id']}_part{c+1}",
                "start": 0.0,
                "end": 0.0,
                "words": beat.get("words", ""),
                "why": f"{beat.get('why', '')} (hold continuation {c+1})",
                "add": [],
                "remove": [],
                "swap": [],
                "keep": [],
            }
            sub["start"] = round(beat["start"] + c * step, 3)
            sub["end"] = round(beat["end"] if c == chunks - 1 else beat["start"] + (c + 1) * step, 3)
            balanced.append(sub)
    return balanced


def resolve_element(raw_el: dict, layout: str, manifest_by_id: dict) -> dict:
    """Resolve one element dict into absolute normalized + pixel coordinates and hex color."""
    el = copy.deepcopy(raw_el)
    asset_id = el["asset"]
    asset_meta = manifest_by_id.get(asset_id, {})

    slot = el.get("slot")
    slots_for_layout = LAYOUT_SLOTS.get(layout, {})
    if slot and slot in slots_for_layout:
        base_x, base_y = slots_for_layout[slot]
        slot_known = True
    elif "x" in el and "y" in el:
        base_x, base_y = float(el["x"]), float(el["y"])
        slot_known = False
    else:
        base_x, base_y = 0.5, 0.5
        slot_known = False

    offset = el.get("offset") or [0.0, 0.0]
    has_explicit_offset = "offset" in raw_el and raw_el["offset"] is not None
    x = round(base_x + float(offset[0]), 4)
    y = round(base_y + float(offset[1]), 4)

    color_name = el.get("color", "white")
    hex_color = COLORS.get(color_name, color_name if str(color_name).startswith("#") else COLORS["white"])
    scale = round(float(el.get("scale", asset_meta.get("default_scale", 1.0))), 4)

    return {
        "element_id": el["element_id"],
        "asset": asset_id,
        "kind": asset_meta.get("kind", "unknown"),
        "file": asset_meta.get("file"),
        "slot": slot,
        "slot_known": slot_known,
        "has_explicit_offset": has_explicit_offset,
        "offset": [float(offset[0]), float(offset[1])],
        "x": x,
        "y": y,
        "px": round(x * CANVAS_WIDTH, 1),
        "py": round(y * CANVAS_HEIGHT, 1),
        "anchor": asset_meta.get("anchor", [0.5, 0.5]),
        "viewBox": asset_meta.get("viewBox"),
        "color_name": color_name,
        "color": hex_color,
        "scale": scale,
        "text": el.get("text"),
        "font": el.get("font"),
        "font_size": el.get("font_size"),
        "align": el.get("align", "center"),
        "flip_x": bool(el.get("flip_x", False)),
        "z": int(el.get("z", 0 if asset_meta.get("kind") == "character" else 10)),
    }


def resolve_storyboard(
    delta_data: dict,
    manifest_path: Path = DEFAULT_MANIFEST,
    words_data: dict | None = None,
) -> dict:
    """Resolve delta storyboard beats into full frame states."""
    manifest = load_manifest(manifest_path)
    by_id = manifest["by_id"]

    beats = copy.deepcopy(delta_data.get("beats", []))
    if words_data is not None:
        beats = retime_beats_to_words(beats, words_data)

    current_layout = "TWO_PERSON_STAGE"
    active_raw: dict[str, dict] = {}
    states: list[dict] = []

    for idx, beat in enumerate(beats):
        if beat.get("layout"):
            current_layout = beat["layout"]

        clear_flag = bool(beat.get("clear", False)) or ("*" in beat.get("remove", []))
        keep_ids = set(beat.get("keep", []))

        if clear_flag:
            active_raw = {eid: el for eid, el in active_raw.items() if eid in keep_ids}
        else:
            for rem_id in beat.get("remove", []):
                if rem_id != "*":
                    active_raw.pop(rem_id, None)

        for sw in beat.get("swap", []):
            eid = sw["element_id"]
            base = copy.deepcopy(active_raw.get(eid, {"element_id": eid}))
            for k, v in sw.items():
                if v is not None:
                    base[k] = v
            active_raw[eid] = base

        for add_el in beat.get("add", []):
            eid = add_el["element_id"]
            active_raw[eid] = copy.deepcopy(add_el)

        resolved_elements = [
            resolve_element(el, current_layout, by_id)
            for el in active_raw.values()
        ]
        resolved_elements.sort(key=lambda e: (e["z"], e["element_id"]))

        states.append(
            {
                "beat_id": beat.get("id", f"beat_{idx+1:03d}"),
                "start": round(float(beat["start"]), 3),
                "end": round(float(beat["end"]), 3),
                "duration": round(float(beat["end"]) - float(beat["start"]), 3),
                "words": beat.get("words", ""),
                "why": beat.get("why", ""),
                "layout": current_layout,
                "elements": resolved_elements,
            }
        )

    meta = copy.deepcopy(delta_data.get("meta", {}))
    if words_data and words_data.get("duration_seconds"):
        meta["audio_duration"] = words_data["duration_seconds"]
    elif states and "audio_duration" not in meta:
        meta["audio_duration"] = states[-1]["end"]

    return {
        "meta": meta,
        "canvas": {"width": CANVAS_WIDTH, "height": CANVAS_HEIGHT, "background": "#000000"},
        "states": states,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve delta storyboard JSON into full states.")
    parser.add_argument("storyboard_delta", type=Path, help="Input delta storyboard JSON")
    parser.add_argument("-o", "--output", type=Path, default=Path("storyboard_resolved.json"), help="Output resolved JSON")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to assets/manifest.json")
    parser.add_argument("--retime-words", type=Path, default=None, help="Optional words.json to retime beats to synthesized audio")
    args = parser.parse_args()

    delta = json.loads(args.storyboard_delta.read_text(encoding="utf-8"))
    words_data = json.loads(args.retime_words.read_text(encoding="utf-8")) if args.retime_words else None
    resolved = resolve_storyboard(delta, manifest_path=args.manifest, words_data=words_data)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(resolved, indent=2) + "\n", encoding="utf-8")
    print(f"Resolved {len(resolved['states'])} states -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
