# Phase 87: Card Recognition Prototype v1

Phase 87 adds the first separate card-recognition channel for calibrated capture regions.

OCR is useful for text-like zones such as pot, stacks, and action labels. It is not reliable for playing cards and suits. This phase creates a dedicated API/UI contract that can later be backed by template matching or a vision model.

## Supported Now

- `POST /capture/recognize-cards`.
- Card-region crop generation from a selected screenshot.
- Card regions are selected by `kind: "cards"` or ids `hero_cards` and `board`.
- Manual `card_hint` support in region config.
- Recognition result artifacts:
  - `card_region_capture`;
  - `card_recognition_result`.
- Capture Calibration UI has:
  - `Check cards` button;
  - `Card hint` field for card regions;
  - card preview table;
  - selected card crop preview.

## Card Hint

Until a real detector is implemented, use `card_hint`:

```json
{
  "id": "hero_cards",
  "kind": "cards",
  "left": 520,
  "top": 620,
  "width": 180,
  "height": 80,
  "card_hint": ["Ah", "Kh"]
}
```

Valid card format:

```text
Ah Kh
As 7d 2c
```

Ranks: `2-9`, `T`, `J`, `Q`, `K`, `A`.

Suits: `c`, `d`, `h`, `s`.

## Workflow

1. Open `/kb/capture-calibration`.
2. Add or select `hero_cards` and `board` regions.
3. Enter `Card hint`.
4. Click `Check cards`.
5. Inspect crop, recognized cards, confidence, method, and warnings.

## Next Step

Replace `manual_hint` with a real detector while keeping the same endpoint and UI response contract.
