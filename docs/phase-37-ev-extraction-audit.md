# Phase 37: EV Extraction Audit

Phase 37 investigated why the first generated real KB nodes returned `quality_status=warning` and `ev_source=not_available`.

## Finding

The TexasSolver output did contain `strategy.action_evs_bb` at the resolved node, but the generated hero combos were not present in the solver strategy map.

Example from the old build:

- build: `kb_fab686baf11f4a1c`
- hero hand: `3c2s`
- board: `2h 2d 2c`
- range profile: `btn_vs_bb_srp_flop_default`
- result: hero combo missing from strategy, so parser fell back to uniform frequencies and no EV.

Root cause: generated spot packs used hero buckets without filtering hero hands by the active IP range profile. This allowed impossible/off-range hero combos into the KB.

## Fix

Implemented range-aware hero generation:

- Added `app.core.range_utils`.
- `generate_hero_hands_for_board` now accepts `allowed_range`.
- `generate_spot_pack` passes `range_profile.ip_range` when a range profile is selected.
- Added support for the internally produced `full_house_or_trips` hero bucket.
- Parser metadata now reports:
  - `requested_hero_combo`;
  - `hero_combo_resolution`;
  - `ev_unavailable_reason`.
- Quality warning messages now include the EV unavailable reason when present.

## Regression Tests

Added `test_phase37_range_aware_generation.py`.

The tests verify:

- hand class parsing for pairs, suited, and offsuit hands;
- range membership checks;
- generated range-profile spot packs only choose hero hands inside the IP range.

## Real Smoke Result After Fix

Created new range-aware real KB build:

- build: `kb_e24364c48ba9437d`
- config: `texas_solver_4324bf9ea7fe79bb`
- planned: `24`
- solved: `4`
- failed: `0`
- quality distribution: `validated: 4`, `unknown: 20`
- EV source: `texas_solver_action_evs` for all 4 solved spots.

Verified `/real-answer` on a new solved spot:

- `status=ready`
- `source=library`
- `solver_kind=texas_solver`
- `is_real_solver=true`
- `quality_status=validated`
- `ev_source=texas_solver_action_evs`

## Recommendation

Continue filling from the new build `kb_e24364c48ba9437d`.

Do not use the old build `kb_fab686baf11f4a1c` as an EV-quality source. It is useful as a diagnostic artifact only because its generated hero hands were not range-aware.

## Remaining Risk

The range parser supports explicit tokens used by this project, such as `AA`, `AQs`, `KQo`, and unqualified two-rank tokens like `KQ`. It still does not implement shorthand expansion such as `22+` or `A2s+`, matching the current backend range validator.
