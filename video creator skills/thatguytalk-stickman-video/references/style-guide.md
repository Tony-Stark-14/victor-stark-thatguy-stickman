# Visual Style Guide (`@thatguytalk` Minimalist Stickman Explainer)

## 1. Visual Philosophy
- **Pure minimalist white-on-black**: Pure black `#000000` canvas with thin, clean white (`#FFFFFF`) outlines.
- **No fills, no shading, no gradients, no scenery**: Shapes are outline-only (interior filled `#000000` only when occluding lines behind them, except tiny eye dots, spiky-hair silhouette tuft, and battery fill).
- **Zero tween animation**: The video is a sequence of **static states**. Elements pop in and out **instantly (hard cuts)**. Nothing slides, fades, scales smoothly, or draws on.
- **Subtle hand-drawn wobble**: Strokes use `stroke-linecap="round"`, `stroke-linejoin="round"`, and slight organic curvature (`±1–2 px`) so lines feel hand-drawn rather than sterile CAD geometry.

## 2. Canvas & Output Specifications
- **Resolution**: `1920x1080` (16:9), pure `#000000` background
- **Frame rate**: `30 fps`
- **Codec**: H.264 (`libx264`), `yuv420p`, AAC audio (`44.1` / `24` kHz)

## 3. Stroke Weights & Proportions (at 1080p)
Measured from reference `1280x720` frames (median `3.0 px` head / `4.0 px` limbs, scaled `1.5×` for `1080p`):
- **Normal standing figure height**: `336 px` (`0.311` of canvas height), centered around `y = 0.507` (head top `~0.35`, feet `~0.66`).
- **Head diameter**: `92 px` (`~27–29%` of total figure height).
- **Head outline stroke**: `4.8 px` at `1080p`.
- **Torso & limb strokes**: `5.0–5.5 px` at `1080p`; dot eyes `r = 4.2 px`.
- **Close-up (`BOTTOM_LEFT_CLOSEUP`)**:
  - Head diameter `330–365 px` (`~0.32–0.34` of canvas height).
  - Head & shoulder stroke width: **`18–22 px`** at `1080p` (proportional to zooming into the character).
  - Eye dots `r = 14 px`, mouth stroke `16 px`.
- **Props & marks**: `4.5–6.5 px` strokes for standard props; `8–12 px` for giant hero icons (`heart_large`, `question_giant`, `magnifying_glass`).

## 4. Cast of 4 Characters
1. **Main "You" (`char_you_*`)**: Round circle head, two solid dot eyes, simple mouth (`neutral`, `smile`, `beaming` with `^ ^` eyes, `worried`, `open`), vertical spine, V-legs, and poses: `neutral`, `gesture`, `gesture_smile`, `hand_chin`, `arms_up`, `arms_folded`, `shrug`, `walking`, `clipboard`, `magnifying_glass`, `brain_head`, `worried_ticks`.
2. **Spiky-haired partner (`char_spiky_*`)**: Round circle head with solid white spiky hair tuft sweeping back on top; poses `neutral`, `smile`, `beaming`, `gesture`.
3. **Long-haired partner (`char_longhair_*`)**: Round circle head with straight layered white hair strands falling past the shoulders; poses `neutral`, `smile`, `gesture`.
4. **Crowd of five (`char_crowd_five`)**: Five identical standing figures bunched horizontally across the center (`x = 0.38..0.62`).

## 5. Typography
- **Dialogue & Thought Bubbles (`dialogue_text`, `bubble_text`)**: Upright casual handwriting (`assets/fonts/PatrickHand-Regular.ttf`, SIL OFL), `42 px` for dialogue above heads, `34 px` inside thought bubbles, centered, max `6 words` per turn.
- **Emphasis Statements (`emphasis_text`)**: Bold clean geometric sans-serif (`assets/fonts/Poppins-Bold.ttf`, SIL OFL), `56 px`, centered horizontally (`"That's the strange part."`).

## 6. Fallback Rule for New Props
When a script introduces a concrete object or diagram not yet in `assets/manifest.json`:
1. Either use a concise `dialogue_text` / `emphasis_text` label, OR draw a new SVG icon matching this style.
2. **New Prop Checklist**:
   - **ViewBox**: sized to `1080p` pixel dimensions at `scale = 1.0` with `~10%` margin (e.g., `0 0 180 180`).
   - **Anchor**: `[0.5, 0.5]` centered (or `[0.5, 1.0]` if floor/bottom-cropped).
   - **Stroke & Fill**: `fill="#000000"` or `fill="none"`, `stroke="currentColor"`, `stroke-width="4.5"` to `"6.0"`, `stroke-linecap="round"`, `stroke-linejoin="round"`.
   - **Color Slot**: Use `currentColor` on primary strokes and add `style="color:#FFFFFF"` on `<svg>`.
   - **Manifest Entry**: Add `{id, kind, file, tags, viewBox, anchor, default_scale, allowed_colors}` to `assets/manifest.json`.
   - **Contact-Sheet Check**: Render a test beat and inspect via `contact_sheet.py` to confirm stroke weight, scale, and readability match adjacent characters.
