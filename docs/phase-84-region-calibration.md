# Phase 84: Region Profiles and Calibration v1

Phase 84 adds named screen regions to the local capture bridge.

The goal is to stop treating the poker table screenshot as one large OCR target. Instead, the capture script can crop stable regions such as hero cards, board cards, pot, action text, and stack labels. Each region can have its own OCR settings.

## Why This Matters

Whole-screen OCR is noisy. Poker table UI has small labels, symbols, suits, and moving elements.

Region profiles make the pipeline more controllable:

- crop only the pixels that matter;
- tune OCR preprocessing per region;
- attach every crop as an inbox artifact;
- inspect OCR confidence and warnings per region;
- assemble incoming text from region OCR before falling back to full screenshot OCR.

## Config

Use `config/capture.local.example.json` as the starting point and copy it to:

```powershell
Copy-Item config\capture.local.example.json config\capture.local.json
```

The important fields are:

```json
{
  "region_profile": "default_table",
  "regions": [
    {
      "id": "pot",
      "kind": "text",
      "left": 560,
      "top": 285,
      "width": 160,
      "height": 40,
      "ocr": {
        "enabled": true,
        "preprocess": {
          "grayscale": true,
          "threshold": true,
          "scale": 3.0
        }
      }
    }
  ]
}
```

Coordinates are relative to the configured full screenshot `region`.

## Commands

Capture with region crops:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --regions --ocr
```

Dry run without sending to the API:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --regions --ocr --no-send
```

Capture regions but disable OCR:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --regions --no-ocr --allow-empty --no-send
```

Override the profile name for one run:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --region-profile pokerstars_default --regions --ocr
```

## Text Priority

The script now uses this text priority:

1. `--text`
2. `--text-file`
3. OCR text from configured regions
4. Full screenshot OCR

This means manual test text always wins, then calibrated region OCR, then broad fallback OCR.

## Inbox Artifacts

The script can attach:

- `screenshot`
- `region_capture`
- `region_ocr_processed_image`
- `region_ocr_result`
- `region_summary`
- `ocr_processed_image`
- `ocr_result`

The Decision Advisor inbox shows a short readable summary for region artifacts.

## Still Not Solved

This phase does not yet detect cards visually.

For card recognition, the next practical step is either:

- template matching / detector for cards and suits;
- table-specific image classifier;
- manual region OCR for text fields plus separate card detector for card zones.
