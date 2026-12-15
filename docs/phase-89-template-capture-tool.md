# Phase 89: Template Capture Tool v1

Phase 89 adds a tool for creating rank and suit templates directly from calibrated screenshots.

Before this phase, the template detector could read files from `assets/card_templates`, but templates had to be prepared manually outside the app. Now templates can be cut from a card region through the API and Capture Calibration UI.

## API

List templates:

```http
GET /capture/card-templates
```

Save a template:

```http
POST /capture/card-templates
```

Payload:

```json
{
  "screenshot_filename": "table_1.png",
  "region": {
    "id": "hero_cards",
    "kind": "cards",
    "left": 520,
    "top": 620,
    "width": 180,
    "height": 80,
    "expected_card_count": 2
  },
  "segment_index": 0,
  "template_type": "rank",
  "template_key": "A",
  "roi": { "left": 0.04, "top": 0.04, "width": 0.22, "height": 0.22 }
}
```

Preview a saved template image:

```http
GET /capture/card-templates/rank/A
GET /capture/card-templates/suit/h
```

## UI Workflow

1. Open `/kb/capture-calibration`.
2. Select a screenshot.
3. Select a card region such as `hero_cards` or `board`.
4. Set `Expected cards`.
5. In `Template Builder`, choose:
   - segment index;
   - type: `rank` or `suit`;
   - key: `A`, `K`, `h`, `s`, etc.;
   - ROI JSON.
6. Click `Save template`.
7. Refresh or inspect the template list.
8. Click `Check cards again`.

## Minimum Useful Template Set

For real use, collect all ranks:

```text
A K Q J T 9 8 7 6 5 4 3 2
```

And all suits:

```text
c d h s
```

Templates should come from the same poker room, table theme, deck style, and window scale as the screenshots.

## Safety

The backend validates:

- template type;
- template key;
- ROI bounds;
- segment index;
- template output path.

Saved templates are restricted to `assets/card_templates`.

After saving, the in-memory template cache is cleared so the detector can use the new template immediately.
