# Phase 81: Situation Inbox v1

Phase 81 adds the first external input gateway for realtime poker situations.

## Goal

External tools can now send raw text or a structured `PokerSituation` into the app before the user asks Decision Advisor for a recommendation.

This is the bridge for future OCR, screen capture, hand-history parsers, local overlays, and other helper processes.

## API

Create inbox item:

```http
POST /decision/inbox
```

Example text payload:

```json
{
  "source": "ocr_local",
  "source_ref": "table_1_hand_123",
  "mode": "text",
  "text": "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check.",
  "actor": "local_operator",
  "auto_parse": true,
  "defaults": {
    "hero_position": "BTN",
    "villain_position": "BB",
    "big_blind": 1
  }
}
```

Supported modes:

- `text`: parse raw text through the Phase 80 parser.
- `structured`: accept a complete `PokerSituation`.
- `hybrid`: accept text plus a structured situation; structured data wins when present.

List inbox items:

```http
GET /decision/inbox?limit=50&source=ocr_local&status=parsed
```

## Statuses

- `received`: accepted but not parsed, usually because `auto_parse=false`.
- `parsed`: a valid `PokerSituation` exists.
- `invalid`: parser or validation could not build a valid situation.
- `duplicate`: same `source/source_ref` or fingerprint was already seen.
- `ignored`: reserved for future filters.

## Persistence

Inbox items are stored as KB events:

```text
decision_situation_inbox_received
```

Metadata includes:

- source and source_ref;
- mode;
- actor;
- raw text;
- parsed situation;
- parse result;
- status;
- warnings;
- normalized spot;
- spot_id;
- dedupe fingerprint.

## Deduplication

V1 checks the most recent inbox events:

- if `source_ref` exists, dedupe by `source + source_ref`;
- if `source_ref` is empty, dedupe by fingerprint of source, mode, text, and situation.

Duplicates return the existing `inbox_id` with status `duplicate`.

## Frontend

The `/kb/decision-advisor` page now has a `Situation Inbox` panel:

- send a test inbox item from the quick text field;
- refresh latest inbox items;
- inspect source, ref, status, hero cards, board, and pot;
- open a valid inbox item in the Advisor form.

## Why It Does Not Auto-Recommend Yet

V1 intentionally stops at parse, validate, normalize, and store. The user still confirms before requesting a recommendation. This avoids accidental solver jobs or misleading advice from noisy OCR input.

Auto-recommend can be added later after OCR confidence, table detection, and duplicate handling are stronger.
