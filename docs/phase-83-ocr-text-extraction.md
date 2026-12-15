# Phase 83: OCR Text Extraction v1

Phase 83 adds an optional OCR layer to the local capture bridge.

## Goal

The capture script can now:

- capture a configured screen region;
- preprocess the image for OCR;
- run optional Tesseract OCR;
- attach OCR text, confidence, warnings, and debug metadata;
- send the result to `/decision/inbox`.

Manual `--text` and `--text-file` still take priority over OCR.

## Requirements

Python dependency:

```text
pytesseract>=0.3.10
```

System dependency:

Install Tesseract OCR separately. On Windows the binary is often:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

Then set it in `config/capture.local.json`:

```json
{
  "ocr": {
    "enabled": true,
    "provider": "tesseract",
    "tesseract_cmd": "C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
    "lang": "eng",
    "min_confidence": 45,
    "save_debug": true,
    "preprocess": {
      "grayscale": true,
      "threshold": false,
      "scale": 2.0
    }
  }
}
```

## Commands

Run OCR capture:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --ocr
```

Dry-run payload:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --ocr --no-send
```

Manual text still overrides OCR:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --ocr --text "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check."
```

Allow empty text for debugging:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --skip-screenshot --allow-empty --no-send
```

## Artifacts

The inbox payload may include:

```json
[
  {
    "kind": "screenshot",
    "path": "captures/table_1_20260521_120301.png"
  },
  {
    "kind": "ocr_processed_image",
    "path": "captures/table_1_20260521_120301_ocr.png"
  },
  {
    "kind": "ocr_result",
    "provider": "tesseract",
    "confidence": 61.4,
    "text": "...",
    "warnings": [],
    "debug": {
      "word_count": 18,
      "image_path": "captures/table_1_20260521_120301.png"
    }
  }
]
```

The Decision Advisor inbox panel shows OCR provider, confidence, and a short text preview when an `ocr_result` artifact exists.

## Limits

OCR v1 is for pipeline validation, not perfect poker-table understanding.

Known limits:

- Tesseract may not read stylized cards or chip text well.
- Card/suit recognition is not solved yet.
- No table/window auto-detection.
- No object detection.
- No continuous capture loop yet.
