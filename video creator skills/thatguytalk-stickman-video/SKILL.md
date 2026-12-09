---
name: thatguytalk-stickman-video
description: >-
  Create minimalist white-on-black stickman explainer videos (1920x1080, 30 fps H.264 MP4 + .srt)
  from either a plain-text narration script (via Kokoro TTS + Phonon-2.5 STT) OR pre-made
  narration audio + .srt captions (without requiring Kokoro/Phonon). Plans static delta states
  synced to speech, validates pacing and color rules, and renders PNG states to MP4 with ffmpeg.
  Use when turning a self-improvement, social-skills, study, mindset, or composure script or
  audio+SRT pair into a @thatguytalk-style stick-figure video.
---

# Stickman Explainer Video (`@thatguytalk` Style)

Convert a plain-text narration script (or pre-made audio + `.srt` captions) into a finished `1920x1080`, `30 fps`, H.264 `yuv420p` MP4 video (plus `.srt` subtitles and a `1 fps` QA contact sheet) using static visual states that pop in and out instantaneously on spoken cues.

## Inputs & Outputs

- **Inputs (choose Path A or Path B)**:
  - **Path A (Script only)**: One plain-text narration script (`script.txt`) — uses Kokoro TTS + Phonon-2.5 STT.
  - **Path B (Pre-made Audio + `.srt` / `words.json`)**: Pre-recorded/generated audio (`.wav`, `.mp3`, `.m4a`) plus `.srt` (or `words.json`) — **skips Kokoro TTS and Phonon STT completely** and works in lightweight Python/Colab containers without `kokoro` or `fermion-research`.
- **Outputs**:
  - `final.mp4` (`1920x1080`, `30 fps`, `h264`, `aac`, pure `#000000` background, no burned captions unless `--burn-captions` is passed)
  - `final.srt` (phrase-level subtitle sidecar derived from word timestamps, or preserved copy of `--srt`)
  - `final_contact_sheet.png` (`1 fps` time-labeled grid for visual QA)

## System & Python Prerequisites

- **Rendering-only (Path B: `--audio` + `--srt` / `--words`)**: Any Python `3.10+`, `ffmpeg` + `ffprobe`, `cairo` (`brew install ffmpeg cairo` or `apt install ffmpeg libcairo2-dev`), and `pip install -r requirements-render.txt` (`Pillow`, `cairosvg`; in Gemini Task / cloud VMs, use `pip install --user -r requirements-render.txt`). No `kokoro` or `fermion-research` needed.
  > **Gemini Cloud Tip**: Because Gemini Web's file picker blocks raw `.wav` uploads, upload audio inside a `.zip` (e.g., `narration_audio.zip`) alongside `.srt`, `script.txt`, and `stickman-skills.zip`, then `unzip -q narration_audio.zip && unzip -q stickman-skills.zip` inside the VM.
- **Full TTS + STT (Path A: `script.txt` only)**: Python `3.10`–`3.12` (required for `spacy`/`thinc` wheels used by `kokoro`), `ffmpeg` + `ffprobe`, `cairo`, and `pip install -r requirements.txt`:
  ```bash
  python3.11 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

## Workflow (Follow in Order)

### Step 1 — Prepare Audio & Word Timestamps
Choose **Option A** (generate audio + timestamps from `script.txt`) OR **Option B** (use existing audio + `.srt`):

**Option A — From `script.txt` (Kokoro TTS + Phonon STT):**
```bash
python scripts/run_pipeline.py path/to/script.txt --output out/final.mp4 --prepare-only --voice am_michael --speed 0.9 --pause 0.70
```

Options:
- `--voice`: `am_michael` (default calm conversational male) or `am_adam`
- `--speed`: speech rate multiplier (default `0.9` — calm, unhurried `@thatguytalk` conversational delivery; `1.0` sounds noticeably rushed over long explanations)
- `--pause`: silence gap between paragraphs/parts in seconds after trimming Kokoro's edge padding (default `0.70` — gives ideas and punchlines natural room to land, matching the ~25% pause ratio of the reference narrator)
- `--phonon-model`: `phonon-2.5-en` (default) or `phonon-2.5` (multilingual)

This runs:
1. `scripts/tts_kokoro.py`: splits `script.txt` by natural paragraphs/story parts (grouping long blocks up to `520` chars instead of splitting every sentence so Kokoro keeps natural breaths and connected prosody), trims Kokoro's outer leading/trailing dead silence (`~25 ms` breath margin), inserts the `0.70 s` pause between paragraphs, and writes a `24 kHz` WAV. For best pacing, format `script.txt` into natural multi-sentence story paragraphs (`~200–520` chars each), adding paragraph breaks after major punchlines or section turns so they get the `0.70 s` breath.
2. `scripts/stt_phonon.py`: runs `fermion transcribe phonon-2.5-en narration.wav --json` to produce `words.json` (`{duration_seconds, text, segments, words: [{text, start, end}]}`).
3. `scripts/make_srt.py`: groups words into non-overlapping phrase cues (`<= 8` words) in `final.srt`.

**Option B — From Pre-Made Audio + `.srt` (No Kokoro or Phonon needed):**
```bash
python scripts/run_pipeline.py --audio path/to/narration.wav --srt path/to/captions.srt --output out/final.mp4 --prepare-only
```
Or, when planning from `.srt` alone before rendering locally/on Colab:
```bash
python scripts/run_pipeline.py --srt path/to/captions.srt --output out/final.mp4 --prepare-only
```
This derives word-level `out/final_work/words.json` proportionally from the `.srt` cues via `scripts/make_srt.py --to-words`, preserves your exact `.srt`, and sets `duration_seconds` from `--audio` (when present) or the last SRT cue.

> **Quick-draft mode**: Calling `python scripts/run_pipeline.py script.txt -o out/final.mp4` (or with `--audio ... --srt ...`) without `--prepare-only` or `--storyboard` runs the full pipeline automatically using a deterministic keyword/layout planner. For publication quality, always run Step 1 -> Step 2 -> Step 3.

### Step 2 — Author the Delta Storyboard JSON
Read `out/final_work/words.json` (or `.srt` cues directly in cloud/planning environments) alongside the script and author `out/storyboard_delta.json` following [references/storyboard-schema.md](references/storyboard-schema.md).

Core delta schema (`meta` + continuous `beats` from `0.0` to full audio duration):
- Beat fields: `id`, `start`, `end` (`<= 2.0 s`), `words`, `why`, `layout` (`TWO_PERSON_STAGE`, `SOLO_CENTER`, `PRESENTER_HERO`, `BOTTOM_LEFT_CLOSEUP`, `CROWD`, `TWO_OBJECT_COMPARISON`, `CAUSAL_DIAGRAM`, `TITLE_CARD`), `clear` (`bool`), `add`, `remove`, `swap`, `keep`.
- Element fields inside `add`/`swap`: `element_id`, `asset` (from `assets/manifest.json`), `slot` (from `LAYOUT_SLOTS[layout]`), `color` (`white`, `green`, `red`, `blue`, `yellow`, `purple`, `dimmed`), optional `scale`, `offset` (`[dx, dy]`), `text` (`<= 6` words for dialogue/bubble), `font` (`"handwriting"` / `"emphasis"`), `font_size`, `z`.

Apply these design & timing rules (details in [references/pacing-and-sync.md](references/pacing-and-sync.md)):
1. **Normalize & segment**: Break at sentence boundaries, clause boundaries, speaker turns, and stressed keywords.
2. **Hard beat cap**: Every beat MUST satisfy `end - start <= 2.0` seconds, preferably `1.0–1.5 s`, covering `0.0` to full `duration_seconds` with zero gaps or overlaps.
3. **Sync lead time**: Trigger each visual change **on or up to `150 ms` BEFORE** its illustrated word (`start = max(0.0, word.start - 0.10)`), never after.
4. **Pick layout per role** ([references/layout-grammar.md](references/layout-grammar.md)):
   - Hook / interpersonal dynamic / dialogue -> `TWO_PERSON_STAGE`
   - Big thesis / giant icon / additive list -> `PRESENTER_HERO`
   - Memory / reflection / realization -> `BOTTOM_LEFT_CLOSEUP`
   - Internal state / anxiety -> `SOLO_CENTER`
   - "Everyone / nobody" -> `CROWD`
   - Concept contrast / flow -> `TWO_OBJECT_COMPARISON` or `CAUSAL_DIAGRAM`
   - Named game / framework -> `TITLE_CARD`
5. **Map ideas to assets** using [references/concept-to-asset-map.md](references/concept-to-asset-map.md) and [references/asset-catalog.md](references/asset-catalog.md).
6. **Obey color semantics** ([references/color-semantics.md](references/color-semantics.md)):
   - `white` (`#FFFFFF`): default characters, dialogue, bubbles, everyday props
   - `green` (`#4EEB2B`): positive flow, checkmarks, sparks/energy, good conversation badge
   - `red` (`#DA0910`): negation `X`, hearts/feeling, anxiety ticks, drained arrows, `FINE`, grade `F`
   - `blue` (`#0A70F8`): time/clocks, scrutiny sight-lines, confusion `?`, `SEEM INTERESTING`, battery fill (never for negation)
   - `yellow` (`#F8F81A`): `???` starbursts and 4-point sparkles
   - `purple` (`#C817CC`): speaker aura rings
   - `dimmed` (`#5A5A5A`): backgrounded character
7. **Keep the screen clean**: Lock character IDs in place within a layout; keep `1–4` non-character elements per beat; cap dialogue/bubble quotes at `<= 6` words; build lists **additively**; show negations by adding `x_mark_small`/`x_mark_large` (`z: 20`) over the prop. Ensure text (`dialogue_text`, `emphasis_text`, `bubble_text`) never overlaps any asset or container border (place elements/text inside `thought_cloud` or `thought_bubble` with `z >= 15` and clear interior padding), and avoid unsupported Unicode glyphs missing from `PatrickHand`/`Caveat` (such as `≠` or `→`; use `"VS."`, `"NOT"`, or SVG arrows/X overlays instead).
8. **New prop fallback**: If an essential concept lacks an asset in `assets/manifest.json`, either use a short label or draw a thin white outline SVG following the checklist in [references/style-guide.md](references/style-guide.md) and register it in `assets/manifest.json`.

### Step 3 — Resolve, Validate, Render & QA
Run the rest of the pipeline with your authored storyboard (or omit `--storyboard` to use the built-in heuristic planner for quick drafts):

```bash
# With Kokoro/Phonon outputs:
python scripts/run_pipeline.py path/to/script.txt \
  --audio out/final_work/narration.wav \
  --words out/final_work/words.json \
  --storyboard out/storyboard_delta.json \
  --output out/final.mp4

# Or directly from pre-made audio + .srt (no Kokoro/Phonon needed):
python scripts/run_pipeline.py \
  --audio path/to/narration.wav \
  --srt path/to/captions.srt \
  --storyboard out/storyboard_delta.json \
  --output out/final.mp4
```

What each stage checks and executes:
1. `scripts/resolve_storyboard.py`: expands deltas (`add`, `remove`, `swap`, `keep`, `clear`) into full frame states with exact pixel coordinates and hex colors (`--retime-words` aligns a template storyboard to newly synthesized audio).
2. `scripts/validate_storyboard.py`: **hard gate** exiting non-zero on beats `> 2.0 s`, timeline gaps/overlaps, uncovered words, unknown assets, forbidden colors or color-semantics violations, out-of-bounds slots, excessive clutter, dialogue `> 6` words, or missing fonts.
3. `scripts/render_video.py`: caches each unique state once as a `1920x1080` PNG (`cairosvg` + `Pillow`), aligns frame counts at `30 fps` to exact audio duration, and encodes `H.264` + `AAC` MP4 via `ffmpeg` (pass `--burn-captions` only if burned subtitles are explicitly wanted).
4. `scripts/contact_sheet.py`: generates `final_contact_sheet.png` (`1 fps` time-labeled grid).

> **Cloud / Artifact-Only Fallback**: If the current environment lacks `ffmpeg`/`cairosvg` or local audio access, never refuse or block. Derive `script.txt` and beat timing straight from the `.srt` cues (using `references/*` + `assets/manifest.json`), deliver the complete schema-valid `storyboard_delta.json`, and provide the `--audio ... --srt ... --storyboard storyboard_delta.json` render command above.

### Step 4 — Visual Contact-Sheet Review (Mandatory)
Inspect `out/final_contact_sheet.png` against [references/qa-checklist.md](references/qa-checklist.md):
- Verify colors, layout anchors, text legibility, zero overlapping collisions, emotional expressions matching the narration, and no dead stretches `> 2.0 s`.
- Fix any defects in `out/storyboard_delta.json` and re-run Step 3 until clean.

## Individual Scripts
- `scripts/tts_kokoro.py script.txt -o narration.wav --voice am_michael --speed 0.9 --pause 0.70`
- `scripts/stt_phonon.py narration.wav -o words.json --model phonon-2.5-en`
- `scripts/make_srt.py words.json -o narration.srt`
- `scripts/make_srt.py narration.srt --to-words -o words.json`
- `scripts/resolve_storyboard.py storyboard_delta.json -o storyboard_resolved.json [--retime-words words.json]`
- `scripts/validate_storyboard.py storyboard_resolved.json --words words.json`
- `scripts/render_video.py storyboard_resolved.json narration.wav -o final.mp4 [--burn-captions narration.srt]`
- `scripts/contact_sheet.py final.mp4 -o contact_sheet.png`

## Reference Library & Worked Examples
- Visual rules & new-prop checklist: [references/style-guide.md](references/style-guide.md)
- Measured layout slots & full-video pattern recipes: [references/layout-grammar.md](references/layout-grammar.md)
- Color rules & validator constraints: [references/color-semantics.md](references/color-semantics.md)
- Script idea -> asset lookup table: [references/concept-to-asset-map.md](references/concept-to-asset-map.md)
- Empirical timing profile & sync rules: [references/pacing-and-sync.md](references/pacing-and-sync.md)
- Delta & resolved JSON schema: [references/storyboard-schema.md](references/storyboard-schema.md)
- Visual SVG catalog & IDs: [references/asset-catalog.md](references/asset-catalog.md)
- Automated & visual QA gates: [references/qa-checklist.md](references/qa-checklist.md)
- Reference measurements & discrepancies: [references/known-discrepancies.md](references/known-discrepancies.md)
- Worked `0:00–1:00` gold-standard example: [examples/example_script_0-60s.txt](examples/example_script_0-60s.txt) and [examples/example_storyboard_0-60s.json](examples/example_storyboard_0-60s.json)
- Brand-new `30 s` generalization example: [examples/new_script_30s.txt](examples/new_script_30s.txt) and [examples/new_script_30s_storyboard.json](examples/new_script_30s_storyboard.json)
