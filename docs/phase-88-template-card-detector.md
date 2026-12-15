# Phase 88: Template Card Detector v1

Phase 88 adds the first real card detector behind `/capture/recognize-cards`.

It uses simple template matching for card ranks and suits. This is not a production vision model, but it moves the pipeline beyond manual `card_hint` only.

## Templates

Templates live in:

```text
assets/card_templates/
```

Expected folders:

```text
assets/card_templates/ranks/
assets/card_templates/suits/
```

Rank filenames should be `A.png`, `K.png`, `Q.png`, `J.png`, `T.png`, `9.png`, etc.

Suit filenames should be `c.png`, `d.png`, `h.png`, `s.png`.

## Detector Flow

1. Crop the calibrated card region.
2. Split the region into card segments.
3. Crop rank ROI from each segment.
4. Crop suit ROI from each segment.
5. Compare each crop against loaded templates.
6. Return the best rank + suit when confidence is high enough.
7. Fall back to `card_hint` when templates are missing or confidence is too low.

## Region Config

Card regions can include:

```json
{
  "expected_card_count": 2,
  "template_threshold": 0.72,
  "rank_roi": { "left": 0.04, "top": 0.04, "width": 0.22, "height": 0.22 },
  "suit_roi": { "left": 0.04, "top": 0.25, "width": 0.18, "height": 0.18 }
}
```

ROI values are relative to each segmented card, not the whole screenshot.

## Methods

The response method can be:

- `template_match`;
- `template_missing_fallback_hint`;
- `low_confidence_fallback_hint`;
- `template_stub`.

Debug metadata includes template counts, segment boxes, scores, threshold, and fallback status.

## Notes

Template matching depends heavily on poker-room theme, window scaling, card back/front style, and screenshot quality. For serious realtime use, collect templates from the exact table setup.
