# Known Discrepancies (Reference Video vs. Skill & Spec)

Observed empirically while measuring `/Users/starkprojects/Desktop/thatguyvideo.mp4` at 1 fps and 10 fps against the prompt/breakdown assumptions:

1. **Reference Video Duration (`9:20` vs `~4:00`)**:
   - The supplied reference file `/Users/starkprojects/Desktop/thatguyvideo.mp4` is `560.67 s` (`9:20`, `1,676` words, `192` Whisper/Phonon segments), not `4:00`. All pattern recipes (`0:00–4:00` plus later callbacks `4:00–9:20`) were inspected; `0:00–1:00` and `0:00–4:00` align with every scene described in the specification.
2. **Breakdown Document Not Attached**:
   - No separate breakdown text file or pre-built reference contact-sheet PNG was present alongside the video; all ground-truth timings, layouts, props, and colors were measured directly from the `1 fps` and `10 fps` extracted video frames and `Phonon-2.5` word timestamps (`source-of-truth order: frames win`).
3. **Reference Holds Occasionally Exceed `2.0 s` (`5` of `46` states in `0:00–1:00`)**:
   - In `0:00–1:00`, the original editor holds five states slightly above `2.0 s`: `20.9–23.3 s` (`2.4 s`), `27.0–29.3 s` (`2.3 s`), `35.0–37.1 s` (`2.1 s`), `39.9–42.0 s` (`2.1 s`), and `51.4–53.6 s` (`2.2 s`).
   - Because our skill enforces a strict `<= 2.0 s` hard gate in `validate_storyboard.py`, `examples/example_storyboard_0-60s.json` splits those five holds cleanly at clause/word boundaries (e.g., expression shift or subtle state progression) while keeping every layout and prop faithful.
4. **Measured Color Hexes (Compression vs. Pure Primaries)**:
   - Core pixel sampling across `561` frames yielded: White `#FFFFFF`, Dimmed Gray `#5A5A5A`, Red `#DA0910`, Green `#4EEB2B`, Blue `#0A70F8`, Yellow `#F8F81A`, Purple `#C817CC`. JPEG/H.264 chroma subsampling (`yuv420p`) shifts anti-aliased edge pixels slightly darker (`#1C51AD` / `#E50309` in naive averages). We use the clean core hexes.
5. **Typography (`PatrickHand` + `Poppins-Bold` vs. Original Fonts)**:
   - The reference uses a specific upright handwriting font (`"How's it goin?"`) and bold geometric sans (`"That's the strange part."`). We bundle open-license `PatrickHand-Regular.ttf` and `Poppins-Bold.ttf` (both SIL OFL), which match proportions closely but differ slightly in glyph kerning and character forms.
6. **Close-Up Scale & Framing**:
   - The reference shows two slightly different bottom-left close-up framings: `0:06–0:10` (thinking hand-on-chin, larger head reaching `y = 0.28..1.00`, `w = 0.26`) vs. `0:54–0:57` (smiling close-up sitting lower `y = 0.53..1.00`, `w = 0.21`). Both SVGs (`char_closeup_thinking` and `char_closeup_smile`) preserve those exact proportional heights and `18–20 px` stroke weights.
7. **Phonon-2.5 CLI & Python Version Requirements**:
   - Verified `fermion transcribe phonon-2.5-en <wav> --json` (from `fermion-research>=0.2.15`) prints progress banners before JSON if stderr/stdout mix; `stt_phonon.py` parses from the first `{`.
   - Verified `kokoro` depends on `spacy`/`thinc` which requires **Python 3.10–3.12** (fails building `thinc` on Python 3.14) and auto-fetches `en-core-web-sm` inside an active virtualenv (`VIRTUAL_ENV`).
8. **Hand-Drawn Line Variation & Spoken vs. Printed Shortening**:
   - In `0:30–0:33`, the narrator says `"Good. You?"` and `"A few more polite lines..."`, while the screen displays `"Good, u?"` and `"Nice weather lately"`. Similarly, `"That was fine"` appears inside a thought bubble at `0:37`. Our worked storyboard reproduces the exact on-screen text from the video frames.
