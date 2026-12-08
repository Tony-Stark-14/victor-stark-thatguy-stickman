#!/usr/bin/env python3
"""One-command pipeline: script.txt (or --audio + --srt) -> words.json -> .srt -> MP4 + contact sheet."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from contact_sheet import build_contact_sheet
from make_srt import build_srt, srt_to_words
from render_video import get_audio_duration, render_video
from resolve_storyboard import DEFAULT_MANIFEST, resolve_storyboard
from validate_storyboard import validate

DEFAULT_VOICE = "am_michael"
DEFAULT_SPEED = 0.9
DEFAULT_PAUSE = 0.70


# Lightweight deterministic heuristic planner used only when no agent-authored --storyboard is passed
CONCEPT_RULES: list[tuple[re.Pattern, str, str, str, str]] = [
    (re.compile(r"\b(phone|scroll|screen|notification)\b", re.I), "smartphone", "white", "SOLO_CENTER", "beside_left_prop"),
    (re.compile(r"\b(noise|loud|sound|volume|voice)\b", re.I), "speaker_icon", "white", "SOLO_CENTER", "above_center_head"),
    (re.compile(r"\b(hour|time|minute|clock|morning|early|seconds|second)\b", re.I), "clock_simple", "blue", "TWO_PERSON_STAGE", "between_figures"),
    (re.compile(r"\b(feel|feeling|felt|heart|emotion|care)\b", re.I), "heart_large", "red", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(idea|lightbulb|realize|click|aha|insight|clever)\b", re.I), "lightbulb", "white", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(brain|mind|head|think|thought|remember|overthink|racing)\b", re.I), "brain", "white", "SOLO_CENTER", "above_center_head"),
    (re.compile(r"\b(spark|excit|energy|alive|bright|present)\b", re.I), "sparkles_four", "yellow", "SOLO_CENTER", "center_sparks"),
    (re.compile(r"\b(anxious|nervous|stress|worry|worried|tense|afraid|scary|scared|panic|dumb)\b", re.I), "stress_ticks", "red", "SOLO_CENTER", "center_ticks"),
    (re.compile(r"\b(people|everyone|everybody|crowd|most of us)\b", re.I), "char_crowd_five", "white", "CROWD", "crowd_center"),
    (re.compile(r"\b(listen|hear|ear)\b", re.I), "ear", "white", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(watch|look|eye|see|notice|curious)\b", re.I), "eye", "white", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(test|grade|judge|fail|score)\b", re.I), "test_page_f", "white", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(good|great|yes|right|win|works|calm|confidence|breath)\b", re.I), "checkmark", "green", "TWO_PERSON_STAGE", "between_figures"),
    (re.compile(r"\b(why|what|how|question|wonder|confus)\b", re.I), "question_giant", "white", "PRESENTER_HERO", "hero_center"),
    (re.compile(r"\b(never|not|don't|can't|stop|no|without|avoid)\b", re.I), "x_mark_large", "red", "PRESENTER_HERO", "hero_center"),
]


def chunk_words_for_beats(words: list[dict], audio_duration: float, max_dur: float = 1.85) -> list[dict]:
    """Segment Phonon words into continuous <= max_dur beat windows aligned <=120ms before onset."""
    if not words:
        return [{"start": 0.0, "end": round(min(max_dur, audio_duration), 3), "words": ""}]

    spans: list[tuple[float, float, str]] = []
    buf: list[dict] = []
    cur_start = 0.0

    for w in words:
        ws = float(w["start"])
        we = float(w["end"])
        if not buf:
            buf.append(w)
            continue

        # Break at punctuation or if adding this word pushes beat > max_dur
        prev_txt = buf[-1]["text"]
        punct_break = prev_txt[-1:] in ".!?,;:" and (ws - cur_start) >= 0.7
        dur_break = (we - cur_start) > max_dur and (ws - cur_start) >= 0.55
        if punct_break or dur_break:
            beat_end = max(cur_start + 0.45, round(ws - 0.08, 3))
            if beat_end - cur_start > max_dur:
                beat_end = round(cur_start + max_dur, 3)
            spans.append((round(cur_start, 3), beat_end, " ".join(x["text"] for x in buf)))
            cur_start = beat_end
            buf = [w]
        else:
            buf.append(w)

    if buf:
        last_txt = " ".join(x["text"] for x in buf)
        rem_end = round(audio_duration, 3)
        while rem_end - cur_start > max_dur:
            nxt = round(cur_start + max_dur, 3)
            spans.append((round(cur_start, 3), nxt, last_txt))
            cur_start = nxt
        spans.append((round(cur_start, 3), rem_end, last_txt))

    return [{"start": s, "end": e, "words": txt} for s, e, txt in spans if e > s]


def build_heuristic_storyboard(script_text: str, words_data: dict) -> dict:
    """Create a valid fallback delta storyboard when no agent storyboard JSON is provided."""
    words = words_data.get("words", [])
    dur = float(words_data.get("duration_seconds") or (words[-1]["end"] if words else 5.0))
    chunks = chunk_words_for_beats(words, dur, max_dur=1.85)
    beats: list[dict] = []

    for idx, ch in enumerate(chunks):
        txt = ch["words"]
        matched = None
        for pat, asset, color, layout, slot in CONCEPT_RULES:
            if pat.search(txt):
                matched = (asset, color, layout, slot)
                break

        add: list[dict] = []
        if matched is None:
            layout = "TWO_PERSON_STAGE"
            add.append({"element_id": "you", "asset": "char_you_gesture_smile" if idx % 2 == 0 else "char_you_smile", "slot": "left_figure", "color": "white"})
            add.append({"element_id": "partner", "asset": "char_spiky_smile", "slot": "right_figure", "color": "white"})
            if txt.strip().endswith("?"):
                add.append({"element_id": "q", "asset": "question_small", "slot": "between_figures", "color": "blue"})
        else:
            asset, color, layout, slot = matched
            if layout == "CROWD":
                add.append({"element_id": "crowd", "asset": "char_crowd_five", "slot": "crowd_center", "color": "white"})
            elif layout == "PRESENTER_HERO":
                add.append({"element_id": "you", "asset": "char_you_gesture", "slot": "presenter", "color": "white"})
                add.append({"element_id": f"prop_{idx}", "asset": asset, "slot": slot, "color": color})
            elif layout == "SOLO_CENTER":
                fig_asset = "char_you_worried" if asset == "stress_ticks" else "char_you_neutral"
                fig_slot = "solo_left" if slot == "beside_left_prop" else "center_figure"
                add.append({"element_id": "you", "asset": fig_asset, "slot": fig_slot, "color": "white"})
                add.append({"element_id": f"prop_{idx}", "asset": asset, "slot": slot, "color": color})
            else:
                add.append({"element_id": "you", "asset": "char_you_smile", "slot": "left_figure", "color": "white"})
                add.append({"element_id": "partner", "asset": "char_longhair_smile", "slot": "right_figure", "color": "white"})
                add.append({"element_id": f"prop_{idx}", "asset": asset, "slot": slot, "color": color})

        beats.append(
            {
                "id": f"beat_{idx+1:03d}",
                "start": ch["start"],
                "end": ch["end"],
                "words": txt,
                "why": f"Auto-mapped concept beat for: {txt[:48]}",
                "layout": layout,
                "clear": True,
                "add": add,
                "remove": [],
                "swap": [],
                "keep": [],
            }
        )

    return {
        "meta": {"title": "Auto-planned Stickman Explainer", "audio_duration": dur},
        "beats": beats,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="End-to-end stickman explainer video pipeline.")
    parser.add_argument("script", nargs="?", type=Path, default=None, help="Input plain-text narration script (optional if --srt or --words is supplied)")
    parser.add_argument("-o", "--output", type=Path, default=Path("final.mp4"), help="Output MP4 path")
    parser.add_argument("--work-dir", type=Path, default=None, help="Directory for intermediate WAV, JSON, SRT, cache")
    parser.add_argument("--storyboard", type=Path, default=None, help="Delta storyboard JSON (recommended: agent-authored)")
    parser.add_argument("--audio", type=Path, default=None, help="Optional existing audio file (.wav/.mp3/.m4a) to skip Kokoro TTS")
    parser.add_argument("--words", type=Path, default=None, help="Optional existing words.json to skip Phonon STT")
    parser.add_argument("--srt", type=Path, default=None, help="Optional existing .srt file to derive words.json and skip Phonon STT")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Kokoro voice (default: {DEFAULT_VOICE})")
    parser.add_argument("--speed", type=float, default=DEFAULT_SPEED, help=f"TTS speed multiplier (default: {DEFAULT_SPEED})")
    parser.add_argument("--pause", type=float, default=DEFAULT_PAUSE, help=f"Pause between paragraphs/parts in seconds (default: {DEFAULT_PAUSE})")
    parser.add_argument("--phonon-model", default="phonon-2.5-en", help="Phonon model alias (default: phonon-2.5-en)")
    parser.add_argument("--retime", action="store_true", help="Retime provided --storyboard beats to match generated words.json")
    parser.add_argument("--burn-captions", action="store_true", help="Burn SRT captions into MP4 (off by default)")
    parser.add_argument("--prepare-only", action="store_true", help="Stop after TTS + STT/SRT preparation so agent can author storyboard")
    args = parser.parse_args()

    if args.script is not None and not args.script.exists():
        parser.error(f"Script file not found: {args.script}")
    if args.audio is not None and not args.audio.exists():
        parser.error(f"Audio file not found: {args.audio}")
    if args.words is not None and not args.words.exists():
        parser.error(f"Words JSON file not found: {args.words}")
    if args.srt is not None and not args.srt.exists():
        parser.error(f"SRT file not found: {args.srt}")

    if args.script is None and args.srt is None and args.words is None:
        parser.error("Provide a narration script path unless --srt or --words is passed.")

    skip_tts_for_srt_prep = bool(args.prepare_only and args.audio is None and args.script is None and (args.srt is not None or args.words is not None))
    if args.audio is None and not skip_tts_for_srt_prep and args.script is None:
        parser.error("Provide a narration script path when synthesizing audio with Kokoro TTS (or pass --audio).")

    out_mp4 = args.output.resolve()
    work_dir = (args.work_dir or out_mp4.parent / f"{out_mp4.stem}_work").resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    wav_path = args.audio.resolve() if args.audio else (work_dir / "narration.wav")
    words_path = args.words.resolve() if args.words else (work_dir / "words.json")
    srt_path = out_mp4.with_suffix(".srt")
    delta_path = work_dir / "storyboard_delta.json"
    resolved_path = work_dir / "storyboard_resolved.json"
    sheet_path = out_mp4.with_name(f"{out_mp4.stem}_contact_sheet.png")

    script_text = args.script.read_text(encoding="utf-8") if args.script else ""

    # 1. TTS (skipped whenever --audio is supplied, or --prepare-only from --srt/--words alone)
    if not args.audio and not skip_tts_for_srt_prep:
        from tts_kokoro import synthesize_script

        synthesize_script(
            text=script_text,
            out_wav=wav_path,
            voice=args.voice,
            speed=args.speed,
            pause_seconds=args.pause,
            segments_json=work_dir / "tts_segments.json",
        )

    # 2. Timing (use --words, else derive from --srt, else Phonon STT)
    if args.words is not None:
        words_data = json.loads(words_path.read_text(encoding="utf-8"))
    elif args.srt is not None:
        audio_dur = get_audio_duration(wav_path) if args.audio is not None else None
        words_data = srt_to_words(args.srt, out_words_json=words_path, audio_duration=audio_dur)
    else:
        from stt_phonon import transcribe_audio

        words_data = transcribe_audio(wav_path, words_path, model=args.phonon_model)

    if not script_text:
        script_text = words_data.get("text", "")

    # 3. SRT (preserve supplied --srt sidecar cleanly, otherwise generate from words.json)
    if args.srt is not None:
        if args.srt.resolve() != srt_path.resolve():
            srt_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(args.srt.resolve(), srt_path)
    else:
        build_srt(words_path, srt_path)

    if args.prepare_only:
        wav_line = f"  AUDIO: {wav_path}\n" if (args.audio or not skip_tts_for_srt_prep) else ""
        print(f"Prepared audio & timing:\n{wav_line}  WORDS: {words_path}\n  SRT:   {srt_path}")
        return 0

    if not wav_path.exists():
        parser.error("Audio file is required for rendering; pass --audio or provide a narration script for Kokoro TTS.")

    # 4. Storyboard (use agent-authored if provided, else heuristic fallback)
    if args.storyboard:
        delta_data = json.loads(args.storyboard.read_text(encoding="utf-8"))
        delta_path.write_text(json.dumps(delta_data, indent=2) + "\n", encoding="utf-8")
        retime_words = words_data if args.retime else None
    else:
        delta_data = build_heuristic_storyboard(script_text, words_data)
        delta_path.write_text(json.dumps(delta_data, indent=2) + "\n", encoding="utf-8")
        retime_words = None

    # 5. Resolve
    resolved = resolve_storyboard(delta_data, manifest_path=DEFAULT_MANIFEST, words_data=retime_words)
    resolved_path.write_text(json.dumps(resolved, indent=2) + "\n", encoding="utf-8")

    # 6. Validate (hard gate)
    errors = validate(resolved, manifest_path=DEFAULT_MANIFEST, words_data=words_data)
    if errors:
        print(f"Validation failed ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    # 7. Render video
    render_info = render_video(
        resolved_json=resolved_path,
        audio_path=wav_path,
        output_mp4=out_mp4,
        cache_dir=work_dir / "state_cache",
        burn_captions_srt=srt_path if args.burn_captions else None,
    )

    # 8. Contact sheet
    build_contact_sheet(out_mp4, sheet_path)

    print(
        f"Pipeline complete!\n"
        f"  MP4:           {out_mp4} ({render_info['target_video_duration']:.2f}s / audio {render_info['audio_duration']:.2f}s)\n"
        f"  SRT:           {srt_path}\n"
        f"  Contact sheet: {sheet_path}\n"
        f"  Storyboard:    {delta_path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
