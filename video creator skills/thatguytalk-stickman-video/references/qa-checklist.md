# QA Checklist & Validation Gates

## 1. Automated Hard Gates (`scripts/validate_storyboard.py`)
Must exit `0` before rendering:
- [ ] **No beat > 2.0 s**: Every beat satisfies `0 < end - start <= 2.0`.
- [ ] **No gaps or overlaps**: Beat timeline is continuous from `<= 0.05 s` to `audio_duration`.
- [ ] **Full word coverage**: Every word in `words.json` falls within a beat window.
- [ ] **Valid asset IDs**: Every `asset` exists in `assets/manifest.json`.
- [ ] **Color & semantic compliance**: Every `color` is in the asset's `allowed_colors` and follows `color-semantics.md` (e.g., red on negations/stress, green on positive flow/checkmarks, yellow on starbursts, never blue on negations).
- [ ] **Bounds & anchor compliance**: Every element lies within valid canvas bounds and uses a defined layout slot (or explicit `offset`).
- [ ] **Density cap**: Non-character elements per beat `<= 5` (target `1–4`).
- [ ] **Dialogue length & fonts**: Every `dialogue_text` / `bubble_text` is `<= 6` words; bundled TTF fonts load cleanly.

## 2. Contact-Sheet Visual QA (`scripts/contact_sheet.py`)
Open the rendered `*_contact_sheet.png` and verify visually:
- [ ] **Colors correct**: White characters/props, green positive badges/arrows, red X/hearts/stress, blue clocks/sight-lines/`?`, yellow sparks/starbursts.
- [ ] **Grid placement**: Figures sit firmly on stage anchors (`0.333` / `0.670` / `0.159` / `0.200`); close-up cropped cleanly at bottom edge.
- [ ] **No bad overlaps**: Text (`dialogue_text`, `emphasis_text`, `bubble_text`) never overlaps faces, hair, props, or container borders (`thought_cloud` / `thought_bubble`); interior items inside filled containers use `z >= 15`, and red X overlays intentionally center over negated props (`z >= 20`).
- [ ] **Expressions fit the line**: `smile`/`beaming` on upbeat moments, `worried` on anxiety, `hand_chin` on thinking.
- [ ] **Pacing**: No visual dead stretch longer than `2.0 s`; visual pop-ins align on or `<= 150 ms` before their keywords.
- [ ] **Legibility**: Handwritten dialogue and thought bubble text are crisp and readable at thumbnail and `1080p` scale.

## 3. Output Verification (`ffprobe`)
- [ ] Resolution is `1920x1080`, `30 fps`, `h264`, `yuv420p`, `aac` audio.
- [ ] Video duration matches `narration.wav` within `1 frame` (`<= 0.033 s`).
- [ ] `.srt` sidecar exists, has non-overlapping cues, and captions are NOT burned in unless `--burn-captions` was passed.
