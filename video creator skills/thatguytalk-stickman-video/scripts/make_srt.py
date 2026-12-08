#!/usr/bin/env python3
"""Convert between Phonon word-timestamp JSON and phrase-level SRT subtitles."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SRT_TIME_RE = re.compile(
    r"^\s*(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})"
)
_TAG_RE = re.compile(r"<[^>]+>|\{[^}]+\}")


def format_srt_time(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm."""
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def parse_srt_time(timestamp: str) -> float:
    """Parse HH:MM:SS,mmm (or .mmm) into seconds."""
    ts = timestamp.strip().replace(",", ".")
    parts = ts.split(":")
    if len(parts) != 3:
        raise ValueError(f"Invalid SRT timestamp: {timestamp!r}")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = float(parts[2])
    return round(hours * 3600 + minutes * 60 + seconds, 3)


def parse_srt(srt_text: str) -> list[dict]:
    """Parse SRT subtitle text into ordered {start, end, text} cues."""
    cleaned = srt_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n+", cleaned.strip())
    cues: list[dict] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        match = None
        time_idx = -1
        for idx, line in enumerate(lines[:3]):
            match = _SRT_TIME_RE.match(line)
            if match:
                time_idx = idx
                break
        if match is None:
            continue

        start = parse_srt_time(match.group(1))
        end = parse_srt_time(match.group(2))
        if end <= start:
            end = round(start + 0.25, 3)

        body = " ".join(lines[time_idx + 1 :])
        body = _TAG_RE.sub("", body)
        body = re.sub(r"\s+", " ", body).strip()
        if not body:
            continue

        cues.append({"start": start, "end": end, "text": body})

    return cues


def srt_to_words(
    srt_path: Path,
    out_words_json: Path | None = None,
    audio_duration: float | None = None,
) -> dict:
    """Convert an existing .srt file into normalized words.json schema without STT."""
    cues = parse_srt(srt_path.read_text(encoding="utf-8"))
    words: list[dict] = []
    segments: list[dict] = []

    for idx, cue in enumerate(cues):
        cs = float(cue["start"])
        ce = float(cue["end"])
        tokens = cue["text"].split()
        segments.append(
            {
                "id": idx,
                "start": round(cs, 3),
                "end": round(ce, 3),
                "text": cue["text"],
            }
        )
        if not tokens:
            continue

        weights = [max(1, len(tok)) for tok in tokens]
        total_w = float(sum(weights))
        span = max(0.01 * len(tokens), ce - cs)
        cursor = cs

        for t_idx, (tok, w) in enumerate(zip(tokens, weights)):
            ws = round(cursor, 3)
            if t_idx == len(tokens) - 1:
                we = round(max(ws + 0.01, ce), 3)
            else:
                cursor += span * (w / total_w)
                we = round(min(ce, max(ws + 0.01, cursor)), 3)
            words.append({"text": tok, "start": ws, "end": we})

    last_cue_end = cues[-1]["end"] if cues else 0.0
    dur = max(float(audio_duration or 0.0), float(last_cue_end))

    normalized = {
        "model": "srt-derived",
        "profile": "srt",
        "engine": "srt",
        "duration_seconds": round(dur, 3),
        "text": " ".join(c["text"] for c in cues),
        "segment_count": len(segments),
        "word_count": len(words),
        "segments": segments,
        "words": words,
    }
    if out_words_json is not None:
        out_words_json.parent.mkdir(parents=True, exist_ok=True)
        out_words_json.write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8")
    return normalized


def wrap_two_lines(text: str, max_line_chars: int = 40) -> str:
    """Split text into at most two balanced lines."""
    if len(text) <= max_line_chars:
        return text
    words = text.split()
    best_split = len(words) // 2
    best_diff = 10**9
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        diff = abs(len(l1) - len(l2))
        if max(len(l1), len(l2)) <= max_line_chars and diff < best_diff:
            best_diff = diff
            best_split = i
    return " ".join(words[:best_split]) + "\n" + " ".join(words[best_split:])


def group_words_to_cues(
    words: list[dict],
    max_words: int = 8,
    max_chars: int = 64,
    pause_split: float = 0.30,
) -> list[dict]:
    """Group word dicts into non-overlapping phrase-level subtitle cues."""
    if not words:
        return []

    cues: list[dict] = []
    buf: list[dict] = []

    def flush() -> None:
        if not buf:
            return
        text = " ".join(w["text"] for w in buf)
        cues.append(
            {
                "start": float(buf[0]["start"]),
                "end": float(buf[-1]["end"]),
                "text": wrap_two_lines(text),
            }
        )
        buf.clear()

    for w in words:
        if buf:
            gap = float(w["start"]) - float(buf[-1]["end"])
            cur_len = sum(len(x["text"]) + 1 for x in buf) + len(w["text"])
            prev_ends_sent = buf[-1]["text"][-1:] in ".!?"
            prev_ends_clause = buf[-1]["text"][-1:] in ",;:" and len(buf) >= 4
            if prev_ends_sent or prev_ends_clause or gap >= pause_split or len(buf) >= max_words or cur_len > max_chars:
                flush()
        buf.append(w)
    flush()

    # Guarantee strictly non-overlapping timestamps and sensible minimum display duration
    for i, cue in enumerate(cues):
        if cue["end"] <= cue["start"]:
            cue["end"] = cue["start"] + 0.25
        if i + 1 < len(cues) and cue["end"] > cues[i + 1]["start"]:
            cue["end"] = max(cue["start"] + 0.1, cues[i + 1]["start"] - 0.01)
    return cues


def build_srt(words_json: Path, out_srt: Path, max_words: int = 8, max_chars: int = 64) -> int:
    data = json.loads(words_json.read_text(encoding="utf-8"))
    words = data.get("words", [])
    cues = group_words_to_cues(words, max_words=max_words, max_chars=max_chars)

    lines: list[str] = []
    for idx, cue in enumerate(cues, start=1):
        lines.append(str(idx))
        lines.append(f"{format_srt_time(cue['start'])} --> {format_srt_time(cue['end'])}")
        lines.append(cue["text"])
        lines.append("")

    out_srt.parent.mkdir(parents=True, exist_ok=True)
    out_srt.write_text("\n".join(lines), encoding="utf-8")
    return len(cues)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert between words.json and phrase-level SRT subtitles.")
    parser.add_argument("input_path", type=Path, help="Input words.json (default) or .srt (with --to-words)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output file path")
    parser.add_argument("--to-words", action="store_true", help="Convert input .srt into words.json")
    parser.add_argument("--audio-duration", type=float, default=None, help="Optional total audio duration (seconds) with --to-words")
    parser.add_argument("--max-words", type=int, default=8, help="Max words per subtitle cue (default: 8)")
    parser.add_argument("--max-chars", type=int, default=64, help="Max characters per cue (default: 64)")
    args = parser.parse_args()

    if args.to_words or args.input_path.suffix.lower() == ".srt":
        out_path = args.output or Path("words.json")
        res = srt_to_words(args.input_path, out_path, audio_duration=args.audio_duration)
        print(f"Derived {res['word_count']} words across {res['segment_count']} SRT cues ({res['duration_seconds']:.2f}s) -> {out_path}")
        return 0

    out_path = args.output or Path("narration.srt")
    count = build_srt(args.input_path, out_path, max_words=args.max_words, max_chars=args.max_chars)
    print(f"Generated {count} SRT cues -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
