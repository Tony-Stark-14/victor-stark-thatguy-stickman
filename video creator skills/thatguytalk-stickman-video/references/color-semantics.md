# Color Semantics & Validation Rules

Measured directly from core non-edge pixels across the reference video frames (`#000000` pure black background):

| Color Name | Exact Hex | Semantic Role | Allowed Assets | Forbidden Uses |
|---|---|---|---|---|
| `white` | `#FFFFFF` | Default for everything: characters, dialogue, thought bubbles, everyday props, neutral diagrams | All characters, everyday props (`smartphone`, `thought_bubble`, `thought_cloud`, `lightbulb`, `brain`, `browser_window`, `coffee_cup`, `elevator_doors`, `disco_ball`, `eye`, `ear`, `speaker_icon`, `brick_wall`, `doorway`, `game_controller`, `magnifying_glass`, `clipboard`, `bread_loaf`, `tshirt`, `test_page`, `lined_sheet`, `question_giant`), dialogue/emphasis text | Never use white for negation X marks or anxiety stress ticks |
| `green` | `#4EEB2B` | Positive flow, rapport, excitement, energy, checkmarks, curiosity, good conversation | `arrow_pair_horizontal`, `arrow_single_right`, `checkmark`, `conversation_badge_green`, `lightning_bolts_up`, `label_energy`, `loop_arrow`, `spark_hunt_title`, `magnifying_glass` | Never use green for negation, failure, anxiety, or drained energy |
| `red` | `#DA0910` | Negation (`X`), emotional feeling / heart, anxiety & stress ticks, drained downward energy, graded `F`, "FINE" enemy, failed conversation | `x_mark_small`, `x_mark_large`, `heart_large`, `heart_small`, `scattered_hearts`, `stress_ticks`, `arrows_down_red`, `fine_wordart`, `conversation_badge_red`, `label_topic`, `arrow_curved_dashed` | Never replace red on `x_mark_*`, `stress_ticks`, `arrows_down_red`, `fine_wordart`, `conversation_badge_red` |
| `blue` | `#0A70F8` | Time & clocks, attention/scrutiny sight-lines, confusion/unnamed questions, mental load / `SEEM INTERESTING` box, battery charge fill | `clock_simple`, `clock_alarm`, `sight_lines_fan`, `question_small`, `orbiting_questions`, `labeled_box_seem_interesting`, `brain`, `thought_bubble`, `battery_icon` | **Strictly forbidden** for negation (`x_mark_*`), positive badges/checks, or yellow starbursts |
| `yellow` | `#F8F81A` | Excitement "sparks" (4-point sparkles) and intense `???` starbursts | `sparkles_four`, `starburst_questions`, `lightbulb`, `radial_burst` | Never use yellow for characters, dialogue, or negation |
| `purple` | `#C817CC` | Rare: wavy aura rings around an expressive/magnetic speaker | `aura_rings` | Reserved for speaker aura/presence |
| `dimmed` | `#5A5A5A` | De-emphasized / background character while focus shifts to partner | Character assets (`char_you_*`, `char_spiky_*`, `char_longhair_*`) | Do not use dimmed for foreground props or primary dialogue |

## Enforcement in `validate_storyboard.py`
The validator enforces:
1. Every element's color name is inside that asset's `allowed_colors` list in `assets/manifest.json`.
2. `x_mark_small`, `x_mark_large`, `arrows_down_red`, `stress_ticks`, `fine_wordart`, `conversation_badge_red`, `label_topic` **must** be `red`.
3. `checkmark`, `conversation_badge_green`, `lightning_bolts_up`, `label_energy` **must** be `green`.
4. `starburst_questions` **must** be `yellow`.
5. `blue` is explicitly rejected on any negation, positive, or starburst asset.
