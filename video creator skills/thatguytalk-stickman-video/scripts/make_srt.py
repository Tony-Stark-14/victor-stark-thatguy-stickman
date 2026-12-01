#!/usr/bin/env python3
"""Generate phrase-level SRT subtitles from Phonon word timestamps."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def format_srt_time(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm."""
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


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
    parser = argparse.ArgumentParser(description="Convert words.json into phrase-level SRT subtitles.")
    parser.add_argument("words_json", type=Path, help="Input words.json from stt_phonon.py")
    parser.add_argument("-o", "--output", type=Path, default=Path("narration.srt"), help="Output SRT path")
    parser.add_argument("--max-words", type=int, default=8, help="Max words per subtitle cue (default: 8)")
    parser.add_argument("--max-chars", type=int, default=64, help="Max characters per cue (default: 64)")
    args = parser.parse_args()

    count = build_srt(args.words_json, args.output, max_words=args.max_words, max_chars=args.max_chars)
    print(f"Generated {count} SRT cues -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
