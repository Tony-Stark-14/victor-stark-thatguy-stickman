---
name: stickman-video-creator-orchestrator
description: >-
  End-to-end orchestrator for creating @thatguytalk-style stickman explainer videos from a
  narration script OR pre-made audio + .srt captions. Automatically selects the best workflow
  for the active environment: strict two-subagent Creation <-> QA loop when subagent and local
  shell tools exist; sequential single-agent render + QA when code/ffmpeg execution exists; or
  cloud artifact planning (clean script.txt + complete schema-valid storyboard_delta.json +
  Colab/local render command) when local execution or audio decoding is unavailable.
---

# Stickman Video Creator Orchestrator

Orchestrate **Creator/Editor** (`thatguytalk-stickman-video`) and **QA/Critic** (`stickman-video-qa`) to turn either a plain-text narration script (`script.txt`) OR pre-made audio + `.srt` captions into a QA-verified `1920x1080`, `30 fps`, H.264 `.mp4` stickman explainer video (plus `.srt` subtitles and contact sheet).

## Skill Resolution (Sibling Repo & Installed Skills)

Resolve `<CREATOR_SKILL_DIR>` and `<QA_SKILL_FILE>` dynamically before starting:

- **`<CREATOR_SKILL_DIR>`** (`thatguytalk-stickman-video`):
  1. Sibling directory relative to this skill: `../thatguytalk-stickman-video` (when running from this repository's `video creator skills/` folder)
  2. Or installed skills directory: `~/.gemini/config/skills/thatguytalk-stickman-video`, `~/.claude/skills/thatguytalk-stickman-video`, or `<WORKSPACE>/.agent/skills/thatguytalk-stickman-video`
- **`<QA_SKILL_FILE>`** (`stickman-video-qa`):
  1. Sibling file/folder relative to this skill: `../stickman-video-qa/SKILL.md` or `../stickman-video-qa.md` (when running from this repository's `video creator skills/` folder)
  2. Or installed skills directory: `~/.gemini/config/skills/stickman-video-qa/SKILL.md`, `~/.claude/skills/stickman-video-qa/SKILL.md`, or `<WORKSPACE>/.agent/skills/stickman-video-qa/SKILL.md`

---

## Execution Mode Selection (Auto-Detect First — Never Refuse)

Inspect which tools are available in the current session and choose **Mode A**, **Mode B**, or **Mode C**. Never stall or refuse solely because `define_subagent`/`invoke_subagent` or local Mac shell tools (`client:*`) are absent or because a remote `.wav` cannot be decoded in text chat.

- **Mode A — Multi-Agent Local Orchestrator** *(preferred when `define_subagent` / `invoke_subagent` / `send_message` AND local shell/file tools exist)*:
  Run two strictly separated persistent subagents (`stickman_video_creator` and `stickman_video_qa`) in a managed feedback loop until `VERDICT: SATISFIED`. Follow Sections **A1–A4** below.
- **Mode B — Single-Agent Code Execution** *(when shell/Python/`ffmpeg` tools exist — including **Gemini Task mode (`Remote computer`)**, Google Colab, or a single-agent CLI — without `invoke_subagent`)*:
  Run **Creator** and **QA/Critic** sequentially in `<PROJECT_DIR>` without conflating their audits:
  1. If inputs were uploaded as archives (e.g., `stickman-skills.zip` and `narration_audio.zip` in Gemini Task mode, where raw `.wav` is blocked by the web uploader), `unzip` them in the VM workspace and run `pip install --user -r requirements-render.txt` if `cairosvg` is missing (`python3`, `ffmpeg`, `ffprobe`, `Pillow`, and `libcairo` are pre-installed in Gemini Task VMs; do not install Kokoro/Phonon when `--audio` + `--srt` are provided).
  2. Act as Creator using `<CREATOR_SKILL_DIR>/SKILL.md` (`--audio` + `--srt` when pre-made audio+SRT are given, skipping Kokoro/Phonon, or `script.txt` with Kokoro+Phonon): prepare `words.json`, author `out/storyboard_delta.json` + custom SVGs (avoiding unsupported font glyphs like `≠`/`→` in `Caveat`/`PatrickHand`), run `resolve_storyboard.py`, `validate_storyboard.py`, `render_video.py`, and `contact_sheet.py`.
  3. Switch to QA Auditor reading `<QA_SKILL_FILE>`: extract fresh `1 fps` + spot frames from `out/final.mp4`, audit all 6 dimensions chronologically, write `qa/stickman_qa_brief_round_<N>.md`, fix every defect back as Creator, and re-render until `VERDICT: SATISFIED` (`0` defects remain across all 6 dimensions). Deliver `final.mp4`, `final.srt`, `final_contact_sheet.png`, `storyboard_delta.json`, and the QA report.
- **Mode C — Cloud Reasoning / Artifact-Only Mode** *(when neither `invoke_subagent` nor local/container `ffmpeg`+`cairosvg` execution exists, e.g. Gemini Web / Task mode with Drive `.srt`/`.wav`)*:
  Follow **Section C** below to deliver a complete, ready-to-render `script.txt`, schema-valid `out/storyboard_delta.json`, self-QA brief, and exact one-command local/Colab render command without needing to decode `.wav` files in chat.

---

## Mode A — Hard Role-Separation Rules

1. **Never run both skills in the same agent.**
   - `stickman_video_creator` uses **only** `<CREATOR_SKILL_DIR>/SKILL.md` and **must never** read or execute `<QA_SKILL_FILE>`.
   - `stickman_video_qa` uses **only** `<QA_SKILL_FILE>` and **must never** read or execute `<CREATOR_SKILL_DIR>/SKILL.md` or modify `script.txt`, `storyboard*.json`, `assets/`, `scripts/`, or `out/final*`.
2. **You are the Coordinator.** Set up the workspace, define and manage the two persistent subagent conversations, route QA briefs back to the Creator, route re-rendered outputs back to the QA auditor, and stop **only** when QA explicitly returns `VERDICT: SATISFIED`.
3. **Never alter the user's narration words** when writing `script.txt` or adding audio breathing pauses in later rounds (if breathing holds are added, insert clean silence or paragraph breaks between existing sentences without rewriting the script text).

## Mode A1 — Pre-Flight Checks & Workspace Setup

1. **Determine Input Path**:
   - **Path 1 (`script.txt` only)**: User supplied a plain-text narration script. Write it verbatim to `<PROJECT_DIR>/script.txt`. (If user only gave a topic/prompt without a script, clarify or confirm the script first.)
   - **Path 2 (Pre-made Audio + `.srt` or `words.json`)**: User supplied existing narration audio (`.wav`/`.mp3`/`.m4a`) and an `.srt` (or `words.json`). Copy them into `<PROJECT_DIR>/input/` and skip Kokoro TTS + Phonon STT using `--audio` + `--srt` (or `--words`).
2. **Locate or create Python environment & verify disk space (`>= 500 MB` free recommended)**:
   - Check an existing Python `3.10`–`3.12` venv (e.g., `<CREATOR_SKILL_DIR>/.venv`, `~/_thatguytalk_test_venv`, `~/.gemini/antigravity/scratch/_thatguytalk_test_venv`, or create `.venv` inside `<PROJECT_DIR>`).
   - For **Path 2 (Audio + `.srt`)**, only `cairosvg`, `PIL`, and `ffmpeg` are required (`pip install -r requirements-render.txt`):
     ```bash
     df -h . && "<VENV_BIN>/python" -c "import cairosvg, PIL; print('render venv ok')" && ffmpeg -version >/dev/null
     ```
   - For **Path 1 (`script.txt` only)**, also verify `kokoro` and `fermion` (`pip install -r requirements.txt`):
     ```bash
     df -h . && "<VENV_BIN>/python" -c "import kokoro, cairosvg, PIL; print('full venv ok')" && "<VENV_BIN>/fermion" --help >/dev/null
     ```
3. **Create a self-contained project directory**:
   - Use an explicit subdirectory in the active workspace (or `~/.gemini/antigravity/scratch/<slug>-stickman-video/`).
   - Copy `<CREATOR_SKILL_DIR>` locally so bespoke SVGs, `assets/manifest.json`, and `scripts/validate_storyboard.py` guardrails stay project-scoped without mutating global skills:
   ```bash
   mkdir -p "<PROJECT_DIR>/out" "<PROJECT_DIR>/qa"
   cp -R "<CREATOR_SKILL_DIR>/"{scripts,assets,references,examples,requirements.txt,requirements-render.txt} "<PROJECT_DIR>/"
   ```

## Mode A2 — Define the Two Persistent Subagents

Call `define_subagent` to register both distinct agent types with `EnableWriteTools: true`, `EnableMCPTools: false`, and `EnableSubagentTools: false`:

### 1. `stickman_video_creator` (Creator / Editor Agent)
Include in `SystemPrompt`:
- Sole domain: `<CREATOR_SKILL_DIR>/SKILL.md` and project-local `references/`, `examples/`, `scripts/`, `assets/`.
- Strictly forbidden from reading or running `<QA_SKILL_FILE>`.
- Always use the verified Python venv (`PATH="<VENV_BIN>:$PATH"` and `<VENV_BIN>/python`).
- Round 1: execute full Step 1 (`--prepare-only`, using `--audio ... --srt ...` if pre-made audio+SRT were supplied, else `script.txt`) -> Step 2 (authored `out/storyboard_delta.json` + custom white-outline SVGs registered in `assets/manifest.json` where needed) -> Step 3 (`resolve_storyboard.py`, `validate_storyboard.py`, `render_video.py`, `contact_sheet.py`) -> Step 4 (`out/final_contact_sheet.png` inspection).
- Revision rounds: read the coordinator-supplied `qa/stickman_qa_brief_round_<N>.md`, fix **every** prescribed item (typography/fonts, bespoke SVGs + manifest, overlaps/clearances, alignment/framing, story/direction/expressions, `<= 3` per-icon reuse cap, breathing holds + `Caveat` emphasis beats, and automated checks in `scripts/validate_storyboard.py`), confirm `validate_storyboard.py` exits `0`, re-render `out/final.mp4` + `out/final.srt` + `out/final_contact_sheet.png`, and visually spot-check every fixed timestamp before reporting back.

### 2. `stickman_video_qa` (QA / Critic Agent)
Include in `SystemPrompt`:
- Sole domain: `<QA_SKILL_FILE>`.
- Strictly forbidden from reading or running `<CREATOR_SKILL_DIR>/SKILL.md` or modifying `script.txt`, `storyboard*.json`, `assets/`, `scripts/`, or `out/final*`.
- Only permitted write outputs: extracted inspection PNGs/grids inside `qa/frames_round_<N>/` and the standalone Markdown QA report `qa/stickman_qa_brief_round_<N>.md`.
- Must extract **fresh** frames from `out/final.mp4` each round (`1 fps` full scan + targeted short-beat / full-res `1920x1080` spot frames) and audit chronologically against `words.json`, `final.srt`, `storyboard_resolved.json`, `render_video.py`, `validate_storyboard.py`, and `assets/` across all **6 QA dimensions**:
  1. Visual impurities, asset overlaps, and collisions
  2. Asset placement, framing, and alignment
  3. Story alignment, direction, and expressions
  4. 100% handwritten font compliance (`PatrickHand-Regular.ttf` / `Caveat-Regular.ttf`), wording, and continuous `STEP 1`–`STEP N` headers
  5. Asset reuse cap (`<= 3` distinct scene runs per non-character icon, `<= 4` per semantic family) and custom SVG creativity
  6. Pacing, `0.4s–0.7s` breathing pauses, and handwritten emphasis punch words
- Must end every reply with an explicit `VERDICT: SATISFIED` (only if zero defects remain across all 6 dimensions) or `VERDICT: NEEDS_CHANGES`, plus exact path to `qa/stickman_qa_brief_round_<N>.md` and timestamped findings.

## Mode A3 — Run the Iterative Creation -> QA Loop

1. **Round 1 — Initial Creation**:
   - Call `invoke_subagent` for `stickman_video_creator` (`Role: "Stickman Video Creator (Round 1)"`) with `<PROJECT_DIR>`, input paths (`script.txt` or `--audio` + `--srt`), `<CREATOR_SKILL_DIR>/SKILL.md`, and `<VENV_BIN>/python`.
   - Stop calling tools and wait for the completion message.
   - Verify `out/final.mp4`, `out/final.srt`, `out/final_contact_sheet.png`, and `out/final_work/storyboard_resolved.json` exist.
2. **Round 1 — Initial QA Audit**:
   - Call `invoke_subagent` for `stickman_video_qa` (`Role: "Stickman Video QA Auditor (Round 1)"`) instructing it to read `<QA_SKILL_FILE>`, extract frames into `qa/frames_round_1/`, audit all 6 dimensions, write `qa/stickman_qa_brief_round_1.md`, and return its `VERDICT`.
   - Stop calling tools and wait for the QA verdict.
3. **Iteration Loop (`Round K = 2, 3, ...`) while `VERDICT: NEEDS_CHANGES`**:
   - Read `qa/stickman_qa_brief_round_<K-1>.md` so you know every concrete fix and guardrail.
   - Use `send_message` on the **existing** `stickman_video_creator` conversation ID (preserving full authoring context) instructing it to implement every item in `qa/stickman_qa_brief_round_<K-1>.md`, pass `validate_storyboard.py` with 0 errors, re-render, and visually verify the fixed frames.
   - Stop calling tools and wait for Creator completion.
   - Use `send_message` on the **existing** `stickman_video_qa` conversation ID instructing it to extract **fresh** frames from the newly rendered `out/final.mp4` into `qa/frames_round_<K>/`, verify every prior fix plus full-timeline regressions across all 6 dimensions, write `qa/stickman_qa_brief_round_<K>.md`, and return `VERDICT: SATISFIED` or `VERDICT: NEEDS_CHANGES`.
   - Stop calling tools and wait for the QA verdict.
4. **Interruption Recovery**:
   - If either subagent stops due to a transient error or restart, run `manage_subagents(Action="list")` and check `out/` / `qa/`. Resume via `send_message` (or re-invoke that role cleanly pointing to the existing `out/` and `qa/` files).

## Mode A4 — Final Verification & Handoff

Once `stickman_video_qa` returns `VERDICT: SATISFIED`:

1. Read the final `qa/stickman_qa_brief_round_<N>.md`.
2. Run a direct final check with `ffprobe` and `validate_storyboard.py` in `<PROJECT_DIR>`:
   ```bash
   ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 "<PROJECT_DIR>/out/final.mp4" && "<VENV_BIN>/python" "<PROJECT_DIR>/scripts/validate_storyboard.py" "<PROJECT_DIR>/out/final_work/storyboard_resolved.json" --words "<PROJECT_DIR>/out/final_work/words.json"
   ```
3. Clean up temporary `qa/frames_round_*` PNG folders (`rm -rf <PROJECT_DIR>/qa/frames_round_*`) while preserving all `qa/stickman_qa_brief_round_*.md` briefs and `out/` deliverables.
4. Present clickable links for `out/final.mp4`, `out/final.srt`, `out/final_contact_sheet.png`, `out/storyboard_delta.json`, `out/final_work/storyboard_resolved.json`, and every round's QA report, summarize each iteration's key fixes, and recommend setting `<PROJECT_DIR>` as the active workspace if none is active.

---

## Section C — Cloud Reasoning / Artifact-Only Fallback

Use this section ONLY when running in an environment without subagent tools or local/sandbox `ffmpeg` + `cairosvg` rendering (for example, cloud web/Task mode inspecting Drive `.srt`/`.wav` inputs):

1. **Read the Creator Reference Kit first** (`<CREATOR_SKILL_DIR>/references/storyboard-schema.md`, `layout-grammar.md`, `asset-catalog.md`, `concept-to-asset-map.md`, `color-semantics.md`, `pacing-and-sync.md`, and `<CREATOR_SKILL_DIR>/assets/manifest.json`) so every key, slot, asset ID, and color strictly matches `resolve_storyboard.py` and `validate_storyboard.py`. Do **not** guess schema keys or ask the user for `resolve_storyboard.py` if it is readable in the skill files.
2. **Parse `.srt` timestamps directly** — you do **not** need to decode binary `.wav`/`.mp3` audio files to plan the storyboard when an `.srt` file is present.
3. **Author and output complete files** (not truncated snippets unless context limits require splitting into downloadable JSON artifacts):
   - Clean `script.txt` (only normalized line wrapping of `.srt` text, preserving every spoken word verbatim).
   - Complete **`storyboard_delta.json`** covering `0.0` continuously to the final timestamp (`<= 2.0 s` per beat, zero gaps/overlaps, valid `manifest.json` asset IDs, valid `LAYOUT_SLOTS` anchors, semantic colors only, `<= 3` non-core asset uses across distinct scene runs, continuous `STEP 1`–`STEP N` badges where applicable, `<= 6` words for `dialogue_text`/`bubble_text`, `Caveat` `emphasis_text` on key punchlines).
   - Any bespoke white-outline SVG snippets needed for unrepresented concepts (plus `manifest.json` entries).
   - **Self-Audit Summary (`stickman_qa_brief.md`)** checking all 6 QA dimensions from `<QA_SKILL_FILE>` against your planned `storyboard_delta.json`.
4. **Provide exact one-line local or Google Colab render instructions**:
   ```bash
   pip install -r requirements-render.txt
   python scripts/run_pipeline.py --audio "<AUDIO_FILE>" --srt "<SRT_FILE>" --storyboard storyboard_delta.json -o out/final.mp4
   ```
   (Adding a note that if running on local Mac Antigravity/CLI with `invoke_subagent`, Mode A renders, runs multi-round frame-by-frame QA on actual MP4 frames, and iterates automatically until `VERDICT: SATISFIED`.)
