---
name: stickman-video-creator-orchestrator
description: >-
  End-to-end two-agent orchestrator for creating @thatguytalk-style stickman explainer videos
  from a narration script. Spawns two strictly separated subagents — a Creator/Editor agent
  (using only thatguytalk-stickman-video) and an independent QA/Critic agent (using only
  stickman-video-qa) — and iterates build, frame-by-frame audit, and revision rounds until the
  QA agent returns VERDICT: SATISFIED. Use whenever the user activates Stickman Video Creator
  Orchestrator, says "Use this skill and create video for this", or asks to generate a stickman
  video using separate Creator and QA agents iterating until QA passes.
---

# Stickman Video Creator Orchestrator

Orchestrate two strictly separated subagents — **Creator/Editor** (`stickman_video_creator`) and **QA/Critic** (`stickman_video_qa`) — in a managed feedback loop to turn a plain-text narration script into a QA-verified `1920x1080`, `30 fps`, H.264 `.mp4` stickman explainer video (plus `.srt` subtitles and contact sheet).

## Skill Resolution (Sibling Repo & Installed Skills)

Resolve `<CREATOR_SKILL_DIR>` and `<QA_SKILL_FILE>` dynamically before launching subagents:

- **`<CREATOR_SKILL_DIR>`** (`thatguytalk-stickman-video`):
  1. Sibling directory relative to this skill: `../thatguytalk-stickman-video` (when running from this repository's `video creator skills/` folder)
  2. Or installed skills directory: `~/.gemini/config/skills/thatguytalk-stickman-video`, `~/.claude/skills/thatguytalk-stickman-video`, or `<WORKSPACE>/.agent/skills/thatguytalk-stickman-video`
- **`<QA_SKILL_FILE>`** (`stickman-video-qa`):
  1. Sibling file/folder relative to this skill: `../stickman-video-qa/SKILL.md` or `../stickman-video-qa.md` (when running from this repository's `video creator skills/` folder)
  2. Or installed skills directory: `~/.gemini/config/skills/stickman-video-qa/SKILL.md`, `~/.claude/skills/stickman-video-qa/SKILL.md`, or `<WORKSPACE>/.agent/skills/stickman-video-qa/SKILL.md`

## Hard Role-Separation Rules

1. **Never run both skills in the same agent.**
   - `stickman_video_creator` uses **only** `<CREATOR_SKILL_DIR>/SKILL.md` and **must never** read or execute `<QA_SKILL_FILE>`.
   - `stickman_video_qa` uses **only** `<QA_SKILL_FILE>` and **must never** read or execute `<CREATOR_SKILL_DIR>/SKILL.md` or modify `script.txt`, `storyboard*.json`, `assets/`, `scripts/`, or `out/final*`.
2. **You are the Coordinator.** Set up the workspace, define and manage the two persistent subagent conversations, route QA briefs back to the Creator, route re-rendered outputs back to the QA auditor, and stop **only** when QA explicitly returns `VERDICT: SATISFIED`.
3. **Never alter the user's narration words** when writing `script.txt` or adding audio breathing pauses in later rounds (if breathing holds are added, insert clean silence or paragraph breaks between existing sentences without rewriting the script text).

---

## Step 1 — Pre-Flight Checks & Workspace Setup

1. **Verify script input**:
   - If the user supplied a narration script directly, write it verbatim to `script.txt`.
   - If the user only provided a topic/prompt without a script, clarify or confirm the script before starting production.
2. **Locate or create the Python 3.11 environment & verify disk space**:
   - Check an existing Python `3.10`–`3.12` venv (e.g., `<CREATOR_SKILL_DIR>/.venv`, `~/_thatguytalk_test_venv`, `~/.gemini/antigravity/scratch/_thatguytalk_test_venv`, or create `.venv` inside `<PROJECT_DIR>` with `python3.11 -m venv .venv && pip install -r requirements.txt`).
   - Verify `kokoro`, `cairosvg`, `PIL`, `fermion`, `ffmpeg`, and disk space (`>= 500 MB` free recommended before rendering):
   ```bash
   df -h . && "<VENV_BIN>/python" -c "import kokoro, cairosvg, PIL; print('venv ok')" && "<VENV_BIN>/fermion" --help >/dev/null
   ```
3. **Create a self-contained project directory**:
   - Use an explicit subdirectory in the active workspace (or `~/.gemini/antigravity/scratch/<slug>-stickman-video/`).
   - Copy `<CREATOR_SKILL_DIR>` locally so bespoke SVGs, `assets/manifest.json`, and `scripts/validate_storyboard.py` guardrails stay project-scoped without mutating global skills:
   ```bash
   mkdir -p "<PROJECT_DIR>/out" "<PROJECT_DIR>/qa"
   cp -R "<CREATOR_SKILL_DIR>/"{scripts,assets,references,examples,requirements.txt} "<PROJECT_DIR>/"
   ```
   - Write `<PROJECT_DIR>/script.txt` verbatim.

---

## Step 2 — Define the Two Persistent Subagents

Call `define_subagent` to register both distinct agent types with `EnableWriteTools: true`, `EnableMCPTools: false`, and `EnableSubagentTools: false`:

### 1. `stickman_video_creator` (Creator / Editor Agent)
Include in `SystemPrompt`:
- Sole domain: `<CREATOR_SKILL_DIR>/SKILL.md` and project-local `references/`, `examples/`, `scripts/`, `assets/`.
- Strictly forbidden from reading or running `<QA_SKILL_FILE>`.
- Always use the verified Python `3.10`–`3.12` venv (`PATH="<VENV_BIN>:$PATH"` and `<VENV_BIN>/python`).
- Round 1: execute full Step 1 (`--prepare-only`) -> Step 2 (authored `out/storyboard_delta.json` + custom white-outline SVGs registered in `assets/manifest.json` where needed) -> Step 3 (`resolve_storyboard.py`, `validate_storyboard.py`, `render_video.py`, `contact_sheet.py`) -> Step 4 (`out/final_contact_sheet.png` inspection).
- Revision rounds: read the coordinator-supplied `qa/stickman_qa_brief_round_<N>.md`, fix **every** prescribed item (typography/fonts, bespoke SVGs + manifest, overlaps/clearances, alignment/framing, story/direction/expressions, `<= 3` per-icon reuse cap, breathing holds + `Caveat` emphasis beats, and automated checks in `scripts/validate_storyboard.py`), confirm `validate_storyboard.py` exits `0`, re-render `out/final.mp4` + `out/final.srt` + `out/final_contact_sheet.png`, and visually spot-check every fixed timestamp before reporting back.

### 2. `stickman_video_qa` (QA / Critic Agent)
Include in `SystemPrompt`:
- Sole domain: `<QA_SKILL_FILE>`.
- Strictly forbidden from reading or running `<CREATOR_SKILL_DIR>/SKILL.md` or modifying `script.txt`, `storyboard*.json`, `assets/`, `scripts/`, or `out/final*`.
- Only permitted write outputs: extracted inspection PNGs/grids inside `qa/frames_round_<N>/` and the standalone Markdown QA report `qa/stickman_qa_brief_round_<N>.md`.
- Must extract **fresh** frames from `out/final.mp4` each round (1fps full scan + targeted short-beat / full-res `1920x1080` spot frames) and audit chronologically against `words.json`, `final.srt`, `storyboard_resolved.json`, `render_video.py`, `validate_storyboard.py`, and `assets/` across all **6 QA dimensions**:
  1. Visual impurities, asset overlaps, and collisions
  2. Asset placement, framing, and alignment
  3. Story alignment, direction, and expressions
  4. 100% handwritten font compliance (`PatrickHand-Regular.ttf` / `Caveat-Regular.ttf`), wording, and continuous `STEP 1`–`STEP N` headers
  5. Asset reuse cap (`<= 3` distinct scene runs per non-character icon, `<= 4` per semantic family) and custom SVG creativity
  6. Pacing, `0.4s–0.7s` breathing pauses, and handwritten emphasis punch words
- Must end every reply with an explicit `VERDICT: SATISFIED` (only if zero defects remain across all 6 dimensions) or `VERDICT: NEEDS_CHANGES`, plus exact path to `qa/stickman_qa_brief_round_<N>.md` and timestamped findings.

---

## Step 3 — Run the Iterative Creation -> QA Loop

1. **Round 1 — Initial Creation**:
   - Call `invoke_subagent` for `stickman_video_creator` (`Role: "Stickman Video Creator (Round 1)"`) with `<PROJECT_DIR>`, `script.txt`, `<CREATOR_SKILL_DIR>/SKILL.md`, and `<VENV_BIN>/python`.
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

---

## Step 4 — Final Verification & Handoff

Once `stickman_video_qa` returns `VERDICT: SATISFIED`:

1. Read the final `qa/stickman_qa_brief_round_<N>.md`.
2. Run a direct final check with `ffprobe` and `validate_storyboard.py` in `<PROJECT_DIR>`:
   ```bash
   ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 "<PROJECT_DIR>/out/final.mp4" && "<VENV_BIN>/python" "<PROJECT_DIR>/scripts/validate_storyboard.py" "<PROJECT_DIR>/out/final_work/storyboard_resolved.json" --words "<PROJECT_DIR>/out/final_work/words.json"
   ```
3. Clean up temporary `qa/frames_round_*` PNG folders (`rm -rf <PROJECT_DIR>/qa/frames_round_*`) while preserving all `qa/stickman_qa_brief_round_*.md` briefs and `out/` deliverables.
4. Present clickable `file://` links for `out/final.mp4`, `out/final.srt`, `out/final_contact_sheet.png`, `out/storyboard_delta.json`, `out/final_work/storyboard_resolved.json`, and every round's QA report, summarize each iteration's key fixes, and recommend setting `<PROJECT_DIR>` as the active workspace if none is active.
