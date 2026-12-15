# Phase 86: Visual Region Editor v2

Phase 86 improves `/kb/capture-calibration` from a numeric form into a practical visual editor.

## Supported Now

- Drag a region rectangle directly on the screenshot.
- Resize the selected rectangle with eight handles.
- Keep regions inside the configured screenshot bounds.
- Move the selected region with arrow keys.
- Use `Shift + arrow` for 10px movement.
- Use `Alt + arrow` to resize by 1px.
- Use `Shift + Alt + arrow` to resize by 10px.
- Add preset regions:
  - `hero_cards`;
  - `board`;
  - `pot`;
  - `hero_stack`;
  - `villain_stack`;
  - `action_text`;
  - `dealer_button`.
- Duplicate the selected region.
- Test OCR for only the selected region or for all regions.
- Show a crop preview for the selected OCR result.
- Show an unsaved changes indicator.

## Workflow

1. Open:

```text
/kb/capture-calibration
```

2. Select a screenshot.

3. Add a preset, for example `Pot`.

4. Drag the rectangle onto the table pot label.

5. Resize it with the handles.

6. Use arrow keys for precise tuning.

7. Click `Проверить выбранный`.

8. Inspect the crop preview and OCR result.

9. Click `Сохранить`.

## Notes

This phase makes region calibration much faster, but it still does not solve visual card recognition.

Card regions can be positioned now, but actual card/suit detection should be handled by a later template matcher or detector.
