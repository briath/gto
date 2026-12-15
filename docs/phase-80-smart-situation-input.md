# Phase 80: Smart Situation Input v1

Phase 80 adds a deterministic text parser for Decision Advisor situations.

## Goal

The user can paste a compact hand description, preview what the app understood, apply it to the Decision Advisor form, and then request a recommendation.

Example:

```text
Hero BTN AhKh 42bb, BB 38bb.
Flop As 7d 2c.
Pot 6.5bb.
BB check, hero to act.
```

## API

```http
POST /decision/parse-situation
```

Request:

```json
{
  "text": "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check.",
  "actor": "local_operator",
  "save_draft": true,
  "defaults": {
    "hero_position": "BTN",
    "villain_position": "BB",
    "big_blind": 1
  }
}
```

Response:

- `valid`: whether a full `PokerSituation` could be built;
- `situation`: parsed situation when valid;
- `confidence`: numeric 0-1 parser confidence;
- `confidence_level`: high, medium, low, or invalid;
- `warnings`: non-fatal parser caveats;
- `missing_fields`: fields the UI should ask the user to fill;
- `errors`: validation errors;
- `parsed_fields`: lightweight preview fields;
- `draft_event_id`: KB event id when draft saving is enabled.

## Parser v1 Supports

- Hero cards: `Ah Kh`, `AhKh`.
- Board cards after `flop`, `turn`, `river`, or `board`.
- Positions: BTN, SB, BB, CO, HJ, UTG, MP.
- Stack sizes in bb near positions: `BTN 42bb`, `BB 38bb`, `BTN stack 31bb`.
- Pot size: `pot 6.5bb`.
- Amount to call: `to call 2.5bb`.
- Simple flop/turn/river action history: villain check or villain bet when facing a call amount.
- Basic Russian aliases for board street/check/pot.

## Draft Events

When `save_draft=true`, the parser records:

- event type: `decision_situation_draft_created`;
- actor;
- raw text;
- parsed fields;
- valid/confidence status;
- warnings/missing fields/errors;
- parsed situation when available.

This lets future phases find common text-input failures and prioritize better parsing.

## Frontend

The `/kb/decision-advisor` page now includes:

- quick text input;
- localStorage draft restore;
- clear draft button;
- parse preview;
- missing field and error display;
- apply-to-form action.

## Limits

This is not a free-form LLM parser yet. It is intentionally deterministic and conservative.

Still not supported:

- Full natural-language action tree parsing.
- Multiway text descriptions.
- Stack sizes in chips with blind-level conversion.
- OCR/screen capture.
- Automatic inference of exact solver node from a complete betting transcript.
