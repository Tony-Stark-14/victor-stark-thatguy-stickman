# Concept-to-Asset Mapping Table

Use this map when converting narration clauses and emotional turns into visual elements. Combine a steady stage cast (`left_figure` + `right_figure` or `presenter`) with `1–4` targeted props/marks per beat.

| Script Concept / Cue | Asset ID | Color | Recommended Layout & Slot | Notes |
|---|---|---|---|---|
| Time, hour, minutes, clock | `clock_simple` | `blue` | `TWO_PERSON_STAGE` -> `between_figures` | Clean blue clock for abstract time |
| Morning, waking up early, alarm | `clock_alarm` | `white` | `TWO_PERSON_STAGE` -> `between_figures` | Use white alarm clock for literal mornings |
| Hour disappears, poof, vanish | `radial_burst` | `white` | `TWO_PERSON_STAGE` -> `between_figures` | Pops in right after `clock_simple` |
| Phone, check phone, distracted | `smartphone` | `white` | `SOLO_CENTER` -> `beside_left_prop` | Pair with `x_mark_small` for "never check" |
| Never, don't, can't, stop, wrong | `x_mark_small` / `x_mark_large` | `red` | Overlay target prop (`right_overlay`, `beside_left_prop`) | Place on top (`z: 20`) of negated prop |
| Remember, think back, memory | `char_closeup_thinking` + `thought_cloud` + `char_seated_table` | `white` | `BOTTOM_LEFT_CLOSEUP` | Thought cloud in upper right |
| Can't recall, blanking, ??? | `thought_bubble` + `bubble_text` (`"? ? ?"`) | `white` | `BOTTOM_LEFT_CLOSEUP` -> `closeup_bubble` | Compact bubble near head |
| Everybody, nobody, most people | `char_crowd_five` (+ `crowd_thought_bubbles`) | `white` | `CROWD` -> `crowd_center` | Universal social behavior |
| Feeling, emotion, how it felt | `heart_large` / `heart_small` | `red` | `PRESENTER_HERO` -> `hero_center` or `between_figures` | Giant red outline heart |
| Felt a hundred times / everywhere | `scattered_hearts` | `red` | `SOLO_CENTER` -> `full_canvas` | Surrounds solo figure |
| Strange, surprising, key thesis | `emphasis_text` (`font: "emphasis"`) | `white` | `PRESENTER_HERO` -> `hero_text` | Bold sans-serif phrase |
| Good / great conversation | `conversation_badge_green` | `green` | `TWO_OBJECT_COMPARISON` -> `left_object` or `lower_right` | Green circle with 2 mini figures |
| Bad / dead conversation | `conversation_badge_red` | `red` | `TWO_OBJECT_COMPARISON` -> `left_object` | Pair with `x_mark_small` |
| Clever idea, insight, click | `lightbulb` | `white` | `TWO_OBJECT_COMPARISON` -> `right_object` or `upper_right` | Add `x_mark_large` if "wasn't clever" |
| Easy natural rapport / flow | `arrow_pair_horizontal` | `green` | `TWO_PERSON_STAGE` -> `between_figures` | Bidirectional arrows |
| Casual / polite small talk | `dialogue_text` (`"How's it goin?"`, `"Good, u?"`) | `white` | `TWO_PERSON_STAGE` -> `above_left_head` / `above_right_head` | Max 6 words, swap on speaker turn |
| Person leaves, walks away | `char_you_walking` + `speed_lines` | `white` | `TWO_PERSON_STAGE` -> `walking_away_right` | Add `thought_bubble` (`"That was fine"`) |
| Conversation stalled / never took off | `arrow_dashed_right` + `x_mark_small` | `white` + `red` | `TWO_OBJECT_COMPARISON` -> `between_arrow` | Dashed arrow cut by red X |
| Big question / what makes it work | `question_giant` | `white` | `PRESENTER_HERO` -> `hero_center` | Giant centered `?` |
| Unresolved mystery / intense `???` | `starburst_questions` | `yellow` | `PRESENTER_HERO` -> `hero_right` | Jagged yellow starburst with `???` |
| Unnamed / confused wonder | `question_small` | `blue` | `SOLO_CENTER` -> `beside_center_right` | Medium blue `?` |
| Wall, barrier, getting in the way | `brick_wall` | `white` | `PRESENTER_HERO` -> `hero_center` | 5x5 brick grid |
| Brain, mental tabs, thoughts | `brain` | `white` | `TWO_PERSON_STAGE` -> `left_thought` | Floats above speaker head |
| Two tabs / mental browser | `browser_window` | `white` | `PRESENTER_HERO` -> `hero_center` | 3 dots, search bar, cursor |
| Nervous, anxious, self-conscious | `char_you_worried` + `stress_ticks` | `white` + `red` | `SOLO_CENTER` | Cycle anxious questions in `thought_bubble` |
| Loud inner voice, speaking | `speaker_icon` | `white` | `SOLO_CENTER` -> `above_center_head` | Audio volume icon |
| Everyday settings list (coffee/elevator/party) | `coffee_cup`, `elevator_doors`, `disco_ball` | `white` | `PRESENTER_HERO` -> `hero_col_top..bot` | Connect with `arrow_branching_three` |
| Watching vs. listening | `eye`, `ear` | `white` | `SOLO_CENTER` | Add `x_mark_small` on `ear` when distracted |
| Scrutiny, attention, looking closely | `sight_lines_fan` | `blue` | `TWO_PERSON_STAGE` -> `left_sight_lines` | 3 diverging blue rays |
| Excitement, enthusiasm, voice speeds up | `lightning_bolts_up` / `sparkles_four` | `green` / `yellow` | Above/around excited speaker | Combine for peak spark moment |
| Magnetic vibe / presence | `aura_rings` | `purple` | `TWO_PERSON_STAGE` -> `right_aura` | Wavy purple concentric rings |
| Drained, flat, dull tone | `arrows_down_red` | `red` | `SOLO_CENTER` -> `center_arrows_down` | 6 downward red arrows |
| Mediocre, "Fine" as enemy | `fine_wordart` | `red` | `PRESENTER_HERO` -> `hero_center` | Jagged red `FINE` |
| Game metaphor | `game_controller` | `white` | `PRESENTER_HERO` -> `hero_center` | Precedes title card |
| Spark Hunt / curiosity / clues | `spark_hunt_title` / `magnifying_glass` | `green`+`white` | `TITLE_CARD` or `PRESENTER_HERO` | Green title + magnifying glass |
| Baking / sourdough / passion example | `bread_loaf` | `white` | `TWO_PERSON_STAGE` -> `between_figures` | Pair with `lightning_bolts_up` |
| Laundry / mundane chore example | `tshirt` | `white` | `TWO_PERSON_STAGE` -> `between_figures` | Pair with neutral/flat faces |
| Follow energy, not topic | `label_energy` + `label_topic` | `green` + `red` | `PRESENTER_HERO` | Green up-arrow vs crossed red down-arrow |
| Overthinking spiral, mental loop | `scribble_cloud` / `loop_arrow` | `white` / `green` | `SOLO_CENTER` -> `above_center_head` | Chaotic scribble vs clean green loop |
| Walking into room + mindset checklist | `doorway` + `hero_list_1..4` | `white` | `PRESENTER_HERO` | Items appear additively |
| Trying to seem interesting -> test -> F | `labeled_box_seem_interesting` -> `lined_sheet` -> `test_page_f` | `blue` / `white`+`red` | `CAUSAL_DIAGRAM` | End on giant `test_page_f` |
| Energy charge / battery | `battery_icon` | `white`+`blue` | `TWO_OBJECT_COMPARISON` -> `left_object` | Blue lightning battery |
| Interviewing / interrogation | `char_you_clipboard` | `white` | `TWO_PERSON_STAGE` -> `left_figure` | Add `x_mark_small` for "not an interview" |
