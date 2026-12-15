# KB Scopes

KB scopes define bounded areas of poker that can be precomputed into the solution library.

## Current Scope

```text
kb_btn_bb_srp_flop_30bb_v1
```

Description:

- NLHE tournament spot.
- BTN vs BB single-raised-pot flop.
- 30bb effective stack.
- BB checks to BTN.
- Starter board and hero bucket coverage.

Default generation parameters live in:

```text
apps/api/app/core/kb_scopes.py
```

## How To Add Future Scopes

Add a new `KnowledgeBaseScope` entry with:

- unique `scope_id`;
- clear name;
- short description;
- `SpotPackGenerateRequest`-compatible payload without `config_id`.

Recommended future scopes:

- `kb_btn_bb_srp_turn_after_cbet_call_30bb_v1`
- `kb_sb_bb_srp_flop_25bb_v1`
- `kb_co_btn_srp_flop_40bb_v1`
- `kb_bb_utg_defense_flop_40bb_v1`

Keep each scope small enough to solve and validate before expanding.
