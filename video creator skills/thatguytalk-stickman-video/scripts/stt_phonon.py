#!/usr/bin/env python3
"""Transcribe narration.wav with Phonon-2.5 (fermion) to extract word-level timestamps."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_fermion_bin() -> str:
    """Locate the fermion CLI in the active Python bin dir or PATH."""
    sibling = Path(sys.executable).parent / "fermion"
    if sibling.exists():
        return str(sibling)
    on_path = shutil.which("fermion")
    if on_path:
        return on_path
    raise FileNotFoundError(
        "fermion CLI not found. Install fermion-research in the active environment: "
        "pip install fermion-research"
    )


def extract_json_payload(raw_stdout: str) -> dict:
    """Parse the JSON object emitted by `fermion transcribe ... --json`."""
    idx = raw_stdout.find("{")
    if idx < 0:
        raise ValueError(f"No JSON object found in fermion output:\n{raw_stdout[:500]}")
    return json.loads(raw_stdout[idx:])


def transcribe_audio(
    audio_path: Path,
    out_json: Path,
    model: str = "phonon-2.5-en",
    threads: int | None = None,
) -> dict:
    """Run Phonon-2.5 transcription and normalize word-level timestamps."""
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    fermion_bin = find_fermion_bin()
    cmd = [fermion_bin, "transcribe", model, str(audio_path), "--json"]
    if threads is not None:
        cmd.extend(["--threads", str(threads)])

    env = os.environ.copy()
    env.setdefault("FERMION_DEVICE", "cpu")

    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(
            f"fermion transcribe failed (exit {proc.returncode}):\n"
            f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
        )

    payload = extract_json_payload(proc.stdout)
    words = [
        {
            "text": str(w["text"]).strip(),
            "start": round(float(w["start"]), 3),
            "end": round(float(w["end"]), 3),
        }
        for w in payload.get("words", [])
        if str(w.get("text", "")).strip()
    ]
    segments = [
        {
            "id": int(s.get("id", i)),
            "start": round(float(s["start"]), 3),
            "end": round(float(s["end"]), 3),
            "text": str(s["text"]).strip(),
        }
        for i, s in enumerate(payload.get("segments", []))
    ]

    normalized = {
        "model": payload.get("model", model),
        "profile": payload.get("profile"),
        "engine": payload.get("engine", "cpu"),
        "duration_seconds": round(float(payload.get("duration_seconds", 0.0)), 3),
        "text": payload.get("text", "").strip(),
        "segment_count": len(segments),
        "word_count": len(words),
        "segments": segments,
        "words": words,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8")
    return normalized


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phonon-2.5 STT to get word timestamps.")
    parser.add_argument("audio", type=Path, help="Input WAV/audio file")
    parser.add_argument("-o", "--output", type=Path, default=Path("words.json"), help="Output words JSON path")
    parser.add_argument("--model", default="phonon-2.5-en", help="Phonon model alias (default: phonon-2.5-en, or phonon-2.5)")
    parser.add_argument("--threads", type=int, default=None, help="Optional CPU thread count")
    args = parser.parse_args()

    res = transcribe_audio(args.audio, args.output, model=args.model, threads=args.threads)
    print(f"Transcribed {res['word_count']} words ({res['duration_seconds']:.2f}s) -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
