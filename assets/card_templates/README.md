# Card Template Assets

Phase 88 uses this folder for simple template matching.

Expected structure:

```text
assets/card_templates/
  ranks/
    A.png
    K.png
    Q.png
    J.png
    T.png
    9.png
    ...
  suits/
    c.png
    d.png
    h.png
    s.png
```

Use templates captured from the same poker room, table theme, scale, and deck style as the calibrated screenshot.

Tips:

- Keep templates tightly cropped around the rank or suit symbol.
- Use PNG files.
- Grayscale is fine; the backend normalizes images internally.
- If matching is unstable, adjust `rank_roi`, `suit_roi`, and `template_threshold` in the region config.
- `card_hint` remains a fallback while templates are incomplete.
