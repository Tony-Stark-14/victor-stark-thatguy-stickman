# Storyboard JSON Schema (`delta` -> `resolved`)

Storyboards are authored in **delta format** (`storyboard_delta.json`) and deterministically expanded by `scripts/resolve_storyboard.py` into **full frame states** (`storyboard_resolved.json`).

---

## 1. Delta Storyboard Schema

```json
{
  "meta": {
    "title": "Optional video title",
    "audio_duration": 60.5
  },
  "beats": [
    {
      "id": "beat_001",
      "start": 0.0,
      "end": 1.6,
      "words": "Some people make small talk",
      "why": "Opening hook: two figures in easy conversation",
      "layout": "TWO_PERSON_STAGE",
      "clear": true,
      "add": [
        {"element_id": "you", "asset": "char_you_gesture_smile", "slot": "left_figure", "color": "white"},
        {"element_id": "partner", "asset": "char_longhair_smile", "slot": "right_figure", "color": "white"},
        {"element_id": "flow", "asset": "arrow_pair_horizontal", "slot": "between_figures", "color": "green"}
      ],
      "remove": [],
      "swap": [],
      "keep": []
    },
    {
      "id": "beat_002",
      "start": 1.6,
      "end": 2.3,
      "words": "so fun",
      "why": "Keep figures locked; remove green arrows before clock reveal",
      "add": [],
      "remove": ["flow"],
      "swap": [],
      "keep": ["you", "partner"]
    }
  ]
}
```

### Top-Level Fields
- `meta` (object): `title` (string), `audio_duration` (float seconds, optional if `--words` is supplied).
- `beats` (array of Beat objects, ordered continuously from `0.0` to `audio_duration`).

### Beat Fields
| Field | Type | Required | Rules |
|---|---|---|---|
| `id` | string | Yes | Unique beat ID (e.g., `"beat_001"`). |
| `start` | number | Yes | Start timestamp in seconds (`>= 0.0`). Must equal previous beat's `end` (`<= 0.02s` tolerance). |
| `end` | number | Yes | End timestamp in seconds (`0 < end - start <= 2.0`). |
| `words` | string | Yes | Narration words spoken during this beat. |
| `why` | string | Yes | Short semantic intent (concept, emotion, emphasis, turn). |
| `layout` | string | When changed | One of `TWO_PERSON_STAGE`, `SOLO_CENTER`, `PRESENTER_HERO`, `BOTTOM_LEFT_CLOSEUP`, `CROWD`, `TWO_OBJECT_COMPARISON`, `CAUSAL_DIAGRAM`, `TITLE_CARD`. |
| `clear` | boolean | No | If `true`, clears all prior elements (except IDs in `keep`) before applying `add`. Use on hard scene cuts. |
| `add` | array | Yes (can be `[]`) | Elements to insert (or replace by matching `element_id`). |
| `remove` | array | Yes (can be `[]`) | List of `element_id` strings to remove (or `["*"]` to clear all except `keep`). |
| `swap` | array | Yes (can be `[]`) | Partial element dicts `{element_id, ...}` updating `asset`, `color`, `text`, `scale`, `slot`, etc. in place. |
| `keep` | array | No | Optional list of `element_id`s retained across `clear: true` or documented as held. |

### Element Fields (inside `add` / `swap`)
| Field | Type | Required | Notes |
|---|---|---|---|
| `element_id` | string | Yes | Stable instance ID across beats until removed. |
| `asset` | string | Yes | Asset ID from `assets/manifest.json` (`dialogue_text`, `emphasis_text`, `bubble_text` for text). |
| `slot` | string | Yes | Anchor slot from `LAYOUT_SLOTS[layout]` (see `references/layout-grammar.md`). |
| `color` | string | Default `"white"` | One of `white`, `green`, `red`, `blue`, `yellow`, `purple`, `dimmed` (must satisfy `allowed_colors` and `color-semantics.md`). |
| `scale` | number | Optional | Multiplier over `default_scale` in `manifest.json` (default `1.0`). |
| `offset` | `[dx, dy]` | Optional | Normalized canvas offset added to `slot` coordinates. |
| `text` | string | For text assets | Text string (`<= 6` words for `dialogue_text` and `bubble_text`). |
| `font` | string | Optional | `"handwriting"` or `"emphasis"`. |
| `font_size` | number | Optional | Override base pixel size at 1080p. |
| `z` | integer | Optional | Draw order (defaults: `0` for characters, `10` for props/marks; set `20` for red X overlays). |

---

## 2. Resolved State Format (`storyboard_resolved.json`)
`resolve_storyboard.py` resolves every beat into an absolute state containing:
- `beat_id`, `start`, `end`, `duration`, `words`, `why`, `layout`
- `elements`: sorted list of elements with resolved `x`, `y` (normalized), `px`, `py` (pixels on `1920x1080`), `color` (hex), `color_name`, `anchor`, `viewBox`, `file`, `kind`, `scale`, `text`, `z`.
