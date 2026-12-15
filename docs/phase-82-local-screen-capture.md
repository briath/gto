# Phase 82: Local Screen Capture Prototype v1

Phase 82 adds the first local capture bridge into Situation Inbox.

## Goal

The prototype captures a configured screen region, stores a screenshot artifact, attaches manual/OCR text, and sends the result to:

```http
POST /decision/inbox
```

This proves the integration path:

```text
screen region -> screenshot artifact -> text -> inbox -> parser -> Decision Advisor
```

## Config

Copy:

```powershell
copy config\capture.local.example.json config\capture.local.json
```

Edit:

```json
{
  "api_base_url": "http://127.0.0.1:8000",
  "source": "screen_capture_local",
  "table_id": "table_1",
  "region": {
    "left": 0,
    "top": 0,
    "width": 1280,
    "height": 720
  },
  "captures_dir": "captures",
  "actor": "local_operator",
  "defaults": {
    "hero_position": "BTN",
    "villain_position": "BB",
    "big_blind": 1
  }
}
```

`config/capture.local.json` and `captures/` are ignored by git.

## Run With Manual Text

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --text "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check."
```

This captures the configured region, stores a PNG in `captures/`, and sends an inbox item with an external artifact:

```json
{
  "kind": "screenshot",
  "path": "captures/table_1_20260520_120301.png"
}
```

## Dry Run

Print the payload without sending:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --text "Hero BTN AhKh..." --no-send
```

Skip screenshot when testing the API payload:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --skip-screenshot --text "Hero BTN AhKh..."
```

## OCR Hook

`extract_text_from_image(image_path)` currently returns an empty string. It is a placeholder for the next phase.

Future options:

- Tesseract;
- EasyOCR;
- PaddleOCR;
- OpenCV template matching;
- card detector / object detector.

## Backend Changes

Inbox requests and items now support:

```json
"external_artifacts": [
  {
    "kind": "screenshot",
    "path": "captures/..."
  }
]
```

Artifacts are persisted in `decision_situation_inbox_received` metadata and returned by `GET /decision/inbox`.

## UI

The Decision Advisor inbox list shows the first artifact path for each item. A valid item can still be opened into the Advisor form.

## Limits

This phase does not perform real OCR yet. It proves capture, artifact storage, inbox integration, and manual text mode.
