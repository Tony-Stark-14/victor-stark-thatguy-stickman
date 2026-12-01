#!/usr/bin/env python3
"""Synthesize narration.wav from a plain-text script using Kokoro TTS (paragraph-level prosody)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24000
DEFAULT_VOICE = "am_michael"
DEFAULT_SPEED = 0.9
DEFAULT_PAUSE = 0.70
ALTERNATIVE_VOICES = ("am_michael", "am_adam")


def split_sentences(text: str) -> list[str]:
    """Normalize whitespace and split text into speakable sentences."""
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return []
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"\'\u201c])', cleaned)
    sentences: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if part[-1] not in ".!?\"'":
            part += "."
        sentences.append(part)
    return sentences


def split_story_parts(text: str, max_chars: int = 520) -> list[str]:
    """Split script by paragraph breaks, grouping long blocks into ~max_chars multi-sentence parts.

    Sending whole paragraphs/parts to Kokoro preserves natural human breaths, cadence,
    and connected sentence prosody instead of resetting acoustic state every sentence.
    """
    raw_paras = [re.sub(r"\s+", " ", p.strip()) for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    parts: list[str] = []

    for para in raw_paras:
        if para[-1] not in ".!?\"'":
            para += "."
        if len(para) <= max_chars:
            parts.append(para)
            continue

        # Group complete sentences up to max_chars so Kokoro fits each part in one pass
        sents = split_sentences(para)
        buf = ""
        for sent in sents:
            candidate = f"{buf} {sent}".strip() if buf else sent
            if buf and len(candidate) > max_chars:
                parts.append(buf)
                buf = sent
            else:
                buf = candidate
        if buf:
            parts.append(buf)
    return parts


def trim_edge_silence(
    audio: np.ndarray,
    sample_rate: int = SAMPLE_RATE,
    rms_thresh: float = 0.004,
    margin_ms: float = 25.0,
    fade_ms: float = 10.0,
) -> np.ndarray:
    """Trim Kokoro's built-in leading/trailing silence while preserving internal pauses and breaths."""
    if len(audio) == 0:
        return audio
    hop = max(1, int(round(0.01 * sample_rate)))
    n_frames = len(audio) // hop
    if n_frames < 3:
        return audio

    frames = audio[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    active = np.flatnonzero(rms >= rms_thresh)
    if len(active) == 0:
        return audio

    margin = int(round((margin_ms / 1000.0) * sample_rate))
    start = max(0, int(active[0]) * hop - margin)
    end = min(len(audio), (int(active[-1]) + 1) * hop + margin)
    trimmed = audio[start:end].copy()

    fade = min(int(round((fade_ms / 1000.0) * sample_rate)), len(trimmed) // 4)
    if fade > 1:
        trimmed[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        trimmed[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return trimmed


def synthesize_script(
    text: str,
    out_wav: Path,
    voice: str = DEFAULT_VOICE,
    speed: float = DEFAULT_SPEED,
    pause_seconds: float = DEFAULT_PAUSE,
    lang_code: str = "a",
    segments_json: Path | None = None,
    max_part_chars: int = 520,
) -> dict:
    """Synthesize text paragraph-by-paragraph with Kokoro and write a 24 kHz mono WAV."""
    try:
        from kokoro import KPipeline
    except ImportError as exc:
        raise RuntimeError(
            "kokoro is not installed. Use a Python 3.10-3.12 virtualenv and run: "
            "pip install -r requirements.txt"
        ) from exc

    parts = split_story_parts(text, max_chars=max_part_chars)
    if not parts:
        raise ValueError("Input script is empty; nothing to synthesize.")

    pipe = KPipeline(lang_code=lang_code, repo_id="hexgrad/Kokoro-82M")
    silence = np.zeros(int(round(pause_seconds * SAMPLE_RATE)), dtype=np.float32)
    inner_silence = np.zeros(int(round(min(0.20, pause_seconds) * SAMPLE_RATE)), dtype=np.float32)

    chunks: list[np.ndarray] = []
    # Short 0.15s lead-in so first word does not clip at t=0.00
    lead_in = np.zeros(int(round(0.15 * SAMPLE_RATE)), dtype=np.float32)
    chunks.append(lead_in)
    cursor_samples = len(lead_in)
    segment_log: list[dict] = []

    for idx, part in enumerate(parts):
        raw_audio_parts: list[np.ndarray] = []
        for _, _, audio in pipe(part, voice=voice, speed=speed):
            arr = np.asarray(audio, dtype=np.float32).reshape(-1)
            if len(arr) > 0:
                raw_audio_parts.append(trim_edge_silence(arr, SAMPLE_RATE))
        if not raw_audio_parts:
            continue

        stitched: list[np.ndarray] = []
        for c_i, arr in enumerate(raw_audio_parts):
            if c_i > 0 and len(inner_silence) > 0:
                stitched.append(inner_silence)
            stitched.append(arr)
        part_audio = np.concatenate(stitched)

        start_s = cursor_samples / SAMPLE_RATE
        chunks.append(part_audio)
        cursor_samples += len(part_audio)
        end_s = cursor_samples / SAMPLE_RATE
        segment_log.append(
            {
                "index": idx,
                "text": part,
                "start": round(start_s, 3),
                "end": round(end_s, 3),
            }
        )
        if idx < len(parts) - 1 and len(silence) > 0:
            chunks.append(silence)
            cursor_samples += len(silence)

    # Short 0.25s tail padding
    chunks.append(np.zeros(int(round(0.25 * SAMPLE_RATE)), dtype=np.float32))
    full_audio = np.concatenate(chunks)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), full_audio, SAMPLE_RATE, subtype="PCM_16")
    duration = len(full_audio) / SAMPLE_RATE

    meta = {
        "voice": voice,
        "speed": speed,
        "pause_seconds": pause_seconds,
        "mode": "paragraph",
        "sample_rate": SAMPLE_RATE,
        "duration_seconds": round(duration, 3),
        "part_count": len(segment_log),
        "segments": segment_log,
    }
    if segments_json is not None:
        segments_json.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize script to WAV paragraph-by-paragraph with Kokoro TTS.")
    parser.add_argument("script", type=Path, help="Input plain-text narration script")
    parser.add_argument("-o", "--output", type=Path, default=Path("narration.wav"), help="Output WAV path")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Kokoro voice (default: {DEFAULT_VOICE}, alt: am_adam)")
    parser.add_argument("--speed", type=float, default=DEFAULT_SPEED, help=f"Speech rate multiplier (default: {DEFAULT_SPEED})")
    parser.add_argument("--pause", type=float, default=DEFAULT_PAUSE, help=f"Pause between paragraphs/parts in seconds (default: {DEFAULT_PAUSE})")
    parser.add_argument("--max-part-chars", type=int, default=520, help="Max characters per story part sent to Kokoro (default: 520)")
    parser.add_argument("--segments-json", type=Path, default=None, help="Optional path to save part synthesis metadata")
    args = parser.parse_args()

    text = args.script.read_text(encoding="utf-8")
    meta = synthesize_script(
        text=text,
        out_wav=args.output,
        voice=args.voice,
        speed=args.speed,
        pause_seconds=args.pause,
        segments_json=args.segments_json,
        max_part_chars=args.max_part_chars,
    )
    print(f"Synthesized {meta['part_count']} paragraph parts -> {args.output} ({meta['duration_seconds']:.2f}s, voice={args.voice})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
