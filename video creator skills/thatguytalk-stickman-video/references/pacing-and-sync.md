# Pacing & Audio-Visual Synchronization Guide

## 1. Empirical Timing Profile (Measured from Reference Video)
Analysis of the reference video (`560.65 s`, `1,676` words, `~3.0` words/sec) at `10 fps` (`0:00–1:05`) and `4 fps` (`1:00–4:10`):
- **State change rate**: `7.08 changes per 10 seconds` in the hook (`0–65 s`), `6.11 changes per 10 seconds` in the body (`60–250 s`).
- **Beat hold distribution (`0–65 s`, 46 states)**:
  - `<= 1.0 s`: `26%` (rapid dialogue turns, pop accents)
  - `1.0–1.5 s`: `39%` (standard clause beats)
  - `1.5–2.0 s`: `24%` (visual reveals)
  - `> 2.0 s`: `11%` (max `2.4 s` in original; **our pipeline strictly enforces `<= 2.0 s`**)
  - **Median hold**: `1.40 s` | **Mean hold**: `1.39 s`
- **Audio-to-visual lead time**: Transitions happen **on the spoken word or up to `150 ms` BEFORE** the word onset (measured range `-160 ms` to `+180 ms`, typically `+40` to `+120 ms` lead), **never noticeably late**.

## 2. Hard Timing & Density Rules
1. **Max beat duration**: Every beat MUST satisfy `0.3 s <= (end - start) <= 2.0 s`.
2. **Continuous coverage**: Beats start at `0.0 s`, have zero gaps or overlaps (`<= 20 ms` tolerance), and cover the full audio duration.
3. **Element budget**: Keep characters locked on stage (`left_figure`, `right_figure`, `presenter`, `closeup_face`) and place **`1–4` non-character elements** per beat (hard validator cap: `5`).
4. **Dialogue cap**: Spoken quotes above heads (`dialogue_text`) and bubble monologues (`bubble_text`) must be **`<= 6` words**, shortened if the narration is longer.

## 3. Script-to-Storyboard Algorithm
1. **Normalize script**: Split the story into natural paragraphs / multi-sentence parts (`~200–520` chars) with blank lines so Kokoro preserves human breaths and connected flow, placing paragraph breaks after key punchlines or transitions; tag quoted dialogue (`"..."`), named concepts/frameworks, additive lists, rhetorical questions, and emotional turns.
2. **Synthesize narration**: Run `scripts/tts_kokoro.py` (`am_michael`, `speed=0.9`, `0.70 s` trimmed inter-paragraph pause — targets `~160–170 wpm` and `~20–25%` breathing room, matching the reference narrator's calm pace) -> `narration.wav`.
3. **Extract word timestamps**: Run `scripts/stt_phonon.py` (`fermion transcribe phonon-2.5-en --json`) -> `words.json`, then `scripts/make_srt.py` -> `narration.srt`.
4. **Segment into beats (`<= 2.0 s`)**:
   - Break at sentence boundaries, clause boundaries (commas, `but`, `so`, `and`), speaker turns, and stressed keywords.
   - If a clause exceeds `2.0 s`, split mid-clause with a visual progression (add an accent mark, swap character expression, or pop a supporting icon).
5. **Assign layout by sentence role**:
   - Opening hook / interpersonal dynamics / dialogue -> `TWO_PERSON_STAGE`
   - Big thesis, giant single concept, additive list -> `PRESENTER_HERO`
   - Remembering, realization, quiet reflection -> `BOTTOM_LEFT_CLOSEUP`
   - Internal state, anxiety, self-monitoring -> `SOLO_CENTER`
   - "Everyone / almost nobody" -> `CROWD`
   - Good vs. bad idea / A -> B -> `TWO_OBJECT_COMPARISON` or `CAUSAL_DIAGRAM`
   - Named game / framework -> `TITLE_CARD`
6. **Map ideas to assets** via `concept-to-asset-map.md` and `color-semantics.md`.
7. **Align timestamps**: Set each beat's `start` to `max(0.0, word_start - 0.10)` (up to `150 ms` before the triggering word).
8. **Animate via deltas, not motion**:
   - **Dialogue**: Swap text above speaker heads on each turn; clear text when narration switches back to narrator.
   - **Lists**: Build **additively** (`add` new item while keeping earlier items on screen).
   - **Negations**: Show the prop on the setup clause, then pop `x_mark_small`/`x_mark_large` (red) on the negating word (`"never"`, `"wasn't"`, `"can't"`).
   - **Emotions**: Swap character pose/expression (`char_you_smile` -> `char_you_worried`) + add one accent mark (`stress_ticks`, `sparkles_four`, `heart_large`).
9. **Resolve, validate, render, review**: Run `resolve_storyboard.py`, `validate_storyboard.py`, `render_video.py`, and `contact_sheet.py`. Visually inspect the contact sheet against `qa-checklist.md` and iterate until clean.
