---
name: stickman-video-qa
description: Critically audit uploaded stickman explainer videos frame-by-frame for visual impurities, asset overlaps, positioning and alignment, story or direction mismatches, handwritten font compliance, asset reuse beyond 2-3 times, custom SVG creativity gaps, and pacing or emphasis pauses. Outputs a standalone Markdown (.md) agent-ready fix brief with exact timestamps and corrections for storyboard JSON, SVGs, fonts, and render scripts. Use whenever the user uploads a stickman or minimalist explainer video and asks to review, QA, audit, check overlaps/fonts/creativity, or generate a Markdown fix brief for their video agent.
---
# Stickman Video QA

Audit rendered stickman explainer videos frame-by-frame and generate a standalone Markdown (`.md`) fix brief that a downstream video-generation agent can execute directly against `storyboard.json`, SVG assets, fonts, and render/validation scripts.

## When to Use

- The user uploads a rendered stickman or minimalist explainer video for quality review.
- The user asks to check every frame for visual impurities, overlapping assets, positioning, story alignment, fonts, repeated icons, creativity gaps, or fast pacing.
- The user wants a downloadable Markdown (`.md`) fix brief formatted for another AI agent.

## Steps

### 1. Inspect Every Frame Against Audio and Story

Scan the video chronologically from start to finish (1fps minimum, checking tight transitions closer if needed). Compare on-screen visuals, text, and timing against the spoken narration at every timestamp.

### 2. Audit Six Quality Dimensions

Evaluate the entire timeline across all six dimensions:

1. **Visual Impurities, Asset Overlaps, and Collisions (Highest Priority)**
   - Flag any two non-paired elements intersecting (text hitting icons, red X marks colliding with character heads or stress lines, sight-lines overlapping props, sparkles drawn over stickman limbs).
   - Flag clipped SVG viewBoxes, cropped thought bubbles, stray artifacts, or low-contrast color clashes (such as red-on-red clutter).

2. **Asset Placement, Framing, and Alignment**
   - Verify solo subjects and character-plus-prop pairs sit balanced around `x=0.50` rather than stranded far left with dead space on the right.
   - Verify multi-item or numbered lists share a single left-aligned `x` anchor and uniform vertical spacing (`dy`), with zero horizontal zig-zagging.
   - Verify negation marks (red X) are centered on and scaled cleanly to the target asset or group.

3. **Story Alignment, Direction, and Expressions**
   - Verify every visual beat matches the spoken story and metaphor.
   - Check arrow and motion directions against narration (for example, attacks or throws must point from attacker to target, not victim to attacker).
   - Flag negation icons that contradict affirmative narration and facial expressions that clash with emanata (such as smiling faces paired with red stress lines).

4. **Handwritten Font Compliance, Wording, and Continuity**
   - Flag any basic or internet-style sans-serif font (such as Inter, Arial, or Helvetica) anywhere in titles, step headers, labels, or dialogue. Require handwritten fonts (`PatrickHand-Regular.ttf` or `Caveat-Regular.ttf`) across 100% of on-screen text.
   - Flag spelling inconsistencies, capitalization/punctuation errors, and dialogue anchored to the wrong character.
   - Flag missing persistent headers during multi-step sections (`STEP 1` through `STEP N` should stay subtly pinned throughout each step).

5. **Asset Reuse Cap (Max 2-3 Uses) and Custom SVG Creativity**
   - Count how often each non-character icon is used across the video (such as clocks, lightbulbs, sparkles, down-arrows, muted speakers, or circles).
   - Flag every asset reused more than 3 times (target 2-3 max so viewers never notice repetition).
   - Identify creativity gaps where generic stock icons stand in for concrete story moments, and prescribe specific bespoke SVG filenames and designs per timestamp.

6. **Pacing, Breathing Pauses, and Emphasis Words**
   - Flag rushed transitions or dense spoken moments that need a `0.4s-0.7s` visual/audio breathing hold so the point lands.
   - Prescribe large handwritten emphasis words synced to high-impact spoken lines so key phrases stand out cleanly on screen.

### 3. Write and Deliver the Markdown Fix Brief (`.md`)

Write the complete agent-ready brief to a Markdown file in the output directory (for example, `qa/stickman_qa_brief.md` or `stickman_qa_brief.md`) and present it to the user (using `google:show_file` if available, or standard workspace links/attachments).

Structure the Markdown file in this exact order so a downstream AI agent can parse and apply it directly:

1. **Overall Summary**: 1-2 sentences on overall quality and top recurring issues.
2. **Global Typography Rules**: Exact handwritten font switch (`PatrickHand-Regular.ttf` / `Caveat-Regular.ttf`) and persistent header rules.
3. **Asset Overlaps and Visual Impurities**: Markdown table with columns `Timeframe`, `Defect`, and `Agent Fix` (using normalized `0.0-1.0` coordinates or hide/clear rules).
4. **Placement and Alignment Fixes**: Timestamped bullet list with exact target anchors.
5. **Story, Direction, and Expression Fixes**: Timestamped bullet list comparing narration vs drawn visual and specifying the fix.
6. **Asset Reuse Audit and Custom SVG Replacements**: Frequency count of overused icons (`> 3` uses) plus timestamped bespoke SVG filenames and descriptions to create.
7. **Pacing, Pauses, and Handwritten Emphasis Beats**: Timestamped list of `0.4s-0.7s` holds and exact handwritten punch words to display.
8. **Validator Guardrails (`validate_storyboard.py`)**: Concrete automated checks for bounding-box collisions, list alignment, 100% handwritten font usage, and `<= 3` max reuse per non-character icon.

## Gotchas

- Always verify every defect and reuse count directly against visible frames and audio. Never invent timestamps or assume an overlap exists without seeing it.
- Keep coordinate suggestions in normalized canvas space (`0.0` to `1.0`) so they map directly to `storyboard.json` regardless of resolution.
- Distinguish intentional layering (a red X crossing out a speaker) from accidental collisions (that red X touching a character's head).
- Keep the Markdown brief crisp and patch-ready rather than verbose, and keep the chat message after showing the `.md` file to a short summary.
