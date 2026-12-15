# Phase 85: Capture Calibration UI v1

Phase 85 adds a browser UI for editing table capture regions.

The goal is to avoid editing `config/capture.local.json` by hand. A user can open the latest screenshot, adjust region rectangles, save the profile, and run a region OCR preview.

## Page

Open:

```text
/kb/capture-calibration
```

The page includes:

- current capture config;
- latest screenshots from `captures/`;
- screenshot preview;
- region overlay boxes;
- region list;
- numeric region editor;
- per-region OCR toggle and preprocessing settings;
- OCR preview table.

## API

Phase 85 adds:

```http
GET /capture/config
PUT /capture/config
GET /capture/screenshots
GET /capture/screenshots/{filename}
POST /capture/test-regions
```

The screenshot endpoint only serves files from the configured `captures_dir`.

## Workflow

1. Make or refresh a table screenshot:

```powershell
python scripts\capture_to_inbox.py --config config\capture.local.json --regions --no-ocr --allow-empty --no-send
```

2. Open `/kb/capture-calibration`.

3. Select the screenshot.

4. Add or edit regions:

- `pot`;
- `hero_cards`;
- `board`;
- `hero_stack`;
- `villain_stack`;
- `action_text`.

5. Enable OCR only for text-like regions.

6. Click `Проверить OCR`.

7. Save the profile.

## Notes

Cards are still not solved by this phase. Card zones can be calibrated now, but reliable card/suit recognition should be handled by a later card detector or template matcher.

OCR preview is a diagnostic tool. It should not automatically be trusted as a final poker situation until confidence, parsing, and region quality are good enough.
