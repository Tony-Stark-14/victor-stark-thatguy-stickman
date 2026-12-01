# Layout Grammar & Pattern Recipes

All coordinates are `(x, y)` fractions of the `1920x1080` canvas (`(0,0)` top-left, `(1,1)` bottom-right). Characters remain **locked in place** within a layout stage while dialogue, props, and accent marks pop in and out.

---

## 1. Core Layouts & Exact Anchor Slots

### `TWO_PERSON_STAGE` (Most Common)
Used for dialogue exchanges, comparisons, rapport, and interpersonal dynamics.
- `left_figure`: `(0.333, 0.507)` — Main "You" (`char_you_*`)
- `right_figure`: `(0.670, 0.507)` — Partner (`char_spiky_*` or `char_longhair_*`)
- `walking_away_right`: `(0.650, 0.512)` — `char_you_walking` facing right
- `walking_speed_lines`: `(0.592, 0.500)` — `speed_lines` behind walking figure
- `between_figures`: `(0.500, 0.495)` — Shared props/arrows (`arrow_pair_horizontal`, `clock_simple`, `heart_small`, `bread_loaf`, `tshirt`)
- `above_left_head`: `(0.333, 0.278)` — Short handwritten dialogue (`<= 6 words`)
- `above_right_head`: `(0.670, 0.278)` — Partner's short handwritten dialogue
- `left_thought` / `right_thought`: `(0.333, 0.215)` / `(0.670, 0.215)` — `brain`, `ear`, `checkmark`, `lightning_bolts_up`
- `right_bubble` / `right_bubble_text`: `(0.575, 0.210)` / `(0.588, 0.180)` — Oval thought bubble above-left of right figure
- `right_aura`: `(0.670, 0.500)` — `aura_rings` centered around partner
- `left_sight_lines`: `(0.480, 0.460)` — `sight_lines_fan` pointing toward right partner

### `SOLO_CENTER`
Used for internal states, emotional overwhelm, or single-subject beats.
- `center_figure`: `(0.500, 0.507)` — Centered figure
- `solo_left`: `(0.350, 0.507)` + `beside_left_prop`: `(0.448, 0.550)` — Solo figure paired with close prop (`smartphone` + `x_mark_small`)
- `beside_center_right`: `(0.604, 0.515)` — Medium accent next to centered figure (`question_small`)
- `above_center_head`: `(0.500, 0.265)` — `brain`, `eye`, `ear`, `speaker_icon`, `scribble_cloud`, `loop_arrow`, `orbiting_questions`
- `center_thought_bubble` / `center_bubble_text`: `(0.575, 0.265)` / `(0.588, 0.235)`
- `center_ticks`: `(0.500, 0.390)` — `stress_ticks` around head
- `center_sparks`: `(0.500, 0.490)` — `sparkles_four`
- `center_arrows_down`: `(0.500, 0.500)` — `arrows_down_red`
- `full_canvas`: `(0.500, 0.500)` — Full-canvas overlay (`scattered_hearts`)

### `PRESENTER_HERO`
Used when presenting a big concept, title, dramatic phrase, or additive list.
- `presenter`: `(0.159, 0.507)` — Small figure on far left gesturing right
- `hero_center` / `hero_text`: `(0.520, 0.500)` — Large hero prop (`heart_large`, `question_giant`, `brick_wall`, `game_controller`, `test_page_f`, `fine_wordart`) or bold `emphasis_text`
- `hero_mid_left`: `(0.343, 0.508)` + `hero_right`: `(0.655, 0.470)` — Dual hero (`heart_large` + `starburst_questions`)
- `hero_branch_arrows`: `(0.220, 0.500)` + `hero_col_top` `(0.580, 0.280)`, `hero_col_mid` `(0.580, 0.500)`, `hero_col_bot` `(0.580, 0.720)` — 3-item additive column
- `hero_list_1..4`: `(0.610, 0.260)`, `(0.680, 0.390)`, `(0.560, 0.520)`, `(0.690, 0.650)` — Additive text list
- `hero_doorway`: `(0.095, 0.500)` — Doorway behind presenter

### `BOTTOM_LEFT_CLOSEUP`
Used for memory, realization, internal monologue, and quiet reflection.
- `closeup_face`: `(0.200, 1.000)` — Enlarged head + shoulders anchored at bottom edge
- `thought_cloud_area`: `(0.674, 0.455)` + `cloud_interior`: `(0.700, 0.460)` — Scalloped `thought_cloud` + `char_seated_table`
- `closeup_bubble` / `closeup_bubble_text`: `(0.385, 0.195)` / `(0.398, 0.165)` — Small oval thought bubble
- `upper_right`: `(0.686, 0.439)` — Idea/icon (`lightbulb`)
- `lower_right`: `(0.686, 0.696)` — Outcome badge (`conversation_badge_green`)

### `CROWD`
Used for "almost everybody", social groups, or universal habits.
- `crowd_center`: `(0.500, 0.500)` — `char_crowd_five` (5 figures spanning `x = 0.35..0.65`)
- `crowd_bubbles`: `(0.500, 0.250)` — `crowd_thought_bubbles`
- `crowd_sparks`: `(0.500, 0.470)` — `sparkles_four`

### `TWO_OBJECT_COMPARISON`
Used for comparing concepts, cause-to-effect icons, or good-vs-rejected ideas.
- `left_object`: `(0.333, 0.500)` — Left icon (`conversation_badge_green`, `browser_window`, `battery_icon`)
- `right_object`: `(0.670, 0.500)` — Right icon (`lightbulb`, `char_you_neutral`, `browser_window`)
- `right_overlay`: `(0.670, 0.500)` — Negation (`x_mark_large`) over right icon
- `between_arrow`: `(0.545, 0.500)` + `between_arrow_overlay`: `(0.565, 0.500)` — `arrow_dashed_right` + `x_mark_small`

### `CAUSAL_DIAGRAM` & `TITLE_CARD`
- `CAUSAL_DIAGRAM`: `diagram_left` `(0.160, 0.500)` -> `diagram_arrow_1` `(0.290, 0.500)` -> `diagram_box` `(0.480, 0.500)` -> `diagram_arrow_2` `(0.660, 0.500)` -> `diagram_right` `(0.790, 0.500)` -> `diagram_above_right` `(0.790, 0.270)`.
- `TITLE_CARD`: `title_hero` `(0.500, 0.500)` (or `title_text` `(0.500, 0.160)` + `title_icon` `(0.500, 0.560)`).

---

## 2. Pattern Recipes from Full Reference Video (1:00–4:00)

1. **Two-Tabs Browser Sequence (`1:06–1:23`)**:
   - Start with `TWO_PERSON_STAGE` + `brain` above `left_figure` (`1:09`).
   - Pop `browser_window` at `hero_center` (`1:11`, Tab 1) paired with `conversation_badge_green` (`1:13`), then `TWO_OBJECT_COMPARISON`: `browser_window` (`left_object`) -> `arrow_single_right` -> `char_you_neutral` (`right_object`, Tab 2).
   - Hard cut to `SOLO_CENTER` with `char_you_worried` + `stress_ticks` (`center_ticks`) and `thought_bubble` cycling 4 rapid self-critical thoughts (`"Do I look nervous?"`, `"Was that weird?"`, etc.), ending with `speaker_icon` above head ("Tab two is loud").
2. **Additive Icon Column (`1:24–1:27`)**:
   - `PRESENTER_HERO`: `presenter` at `(0.159, 0.507)` + `arrow_branching_one` (`hero_branch_arrows`) -> `coffee_cup` at `hero_col_top` (`1:24`), then swap arrow to `arrow_branching_two` + add `elevator_doors` at `hero_col_mid` (`1:26`), then swap arrow to `arrow_branching_three` + add `disco_ball` at `hero_col_bot` (`1:27`) so arrows compound 1 -> 2 -> 3.
3. **Eye + Ear + Red X Sequence (`1:28–1:31`)**:
   - `SOLO_CENTER`: `eye` at `above_center_head` (`1:28`), add `ear` at `beside_center_right` (`1:30`), then overlay `x_mark_small` (red) over `ear` (`1:31`, "can't watch yourself and listen at the same time").
4. **Baking vs. Laundry Spark (`2:24–2:57`)**:
   - `TWO_PERSON_STAGE`: `"How was ur weekend?"` -> `"Just did some baking"` -> `bread_loaf` at `between_figures` + `lightning_bolts_up` (green) above right + `sparkles_four` (yellow) around partner!
   - Contrast with `"I did laundry"`: `tshirt` at `between_figures` + flat/no sparks, followed by `x_mark_small` on `question_small`.
5. **`SPARK HUNT` Title Card (`2:07–2:09`)**:
   - `PRESENTER_HERO`: `game_controller` (`2:07`) -> hard cut to `TITLE_CARD` with `spark_hunt_title` (`2:08–2:09`, green `SPARK HUNT` + large white `magnifying_glass`).
6. **`ENERGY` vs. `TOPIC` Arrows (`2:55–2:57`)**:
   - `PRESENTER_HERO`: `presenter` + `label_energy` (green arrow angling up-right) at `hero_energy_arrow`, then add `label_topic` (red arrow angling down-right with built-in red X) at `hero_topic_arrow`.
7. **`SEEM INTERESTING` Causal Diagram -> Graded `F` (`3:20–3:41`)**:
   - `PRESENTER_HERO` with `doorway` + additive list (`hero_list_1..4`: `"Be interesting"`, `"Say something smart"`, `"Have a story ready"`, `"Seem fun"`).
   - Hard cut to `CAUSAL_DIAGRAM`: `char_you_neutral` -> `arrow_single_right` -> `labeled_box_seem_interesting` (blue) -> `arrow_single_right` -> `lined_sheet` (`3:36`), then add `test_page_f` at `diagram_above_right` (`3:38`), then cut to `PRESENTER_HERO` with giant `test_page_f` (`3:40–3:41`, red-circled `F`).
