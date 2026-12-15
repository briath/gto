# Range Format

The current TexasSolver integration accepts comma-separated hand tokens.

Supported examples:

- Pairs: `AA`, `KK`, `22`
- Suited hands: `AKs`, `QJs`, `98s`
- Offsuit hands: `AKo`, `QJo`
- Rank class without suitedness: `AK`, `KQ`
- Weights: `AQs:0.75`, `99:0.5`

Example:

```text
AA,KK,QQ,AKs,AQo,KQs:0.75,JTs:0.5
```

Not supported yet:

- Shorthand such as `22+`, `A2s+`, `KTo+`
- 13x13 matrix editing
- Per-combo card-specific ranges like `AsKs`

Weights must be between `0` and `1`.

## Canonical Order

The backend normalizes ranges before solving and caching.

Examples:

```text
AKs,AA -> AA,AKs
AQs:1.0 -> AQs
AQs:0.50 -> AQs:0.5
```

This means equivalent ranges share the same cache key.

## Visual Matrix

The frontend range matrix uses the standard 13x13 layout:

- diagonal: pairs
- upper triangle: suited hands
- lower triangle: offsuit hands

Click a hand to cycle its weight. Right-click paints the selected quick weight.
