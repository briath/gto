# Phase 146 - Knowledge Base Seed Pack

Phase 146 starts filling the knowledge base with reproducible solved spots.

## Goal

Make `/decision/from-json` capable of returning `ready / library` for seeded spots instead of only `queued` or fallback.

## Seed Scope

The first seed pack targets:

- NLHE tournament chipEV placeholder spots.
- Heads-up postflop.
- BTN vs BB.
- Single-raised pot.
- Flop decision after BB checks to BTN.
- Stack depths from `config/kb_seed/btn_vs_bb_flop_seed.json`.

## Config

```text
config/kb_seed/btn_vs_bb_flop_seed.json
```

The config defines:

- boards;
- hero hands;
- stack depths;
- pot size;
- preflop action line;
- solver kind;
- config name.

## CLI

Preview:

```bash
python scripts/seed_kb_mvp.py --mode preview --limit 10
```

Create/solve demo records:

```bash
python scripts/seed_kb_mvp.py --mode solve --limit 50
```

Overwrite existing done records:

```bash
python scripts/seed_kb_mvp.py --mode solve --overwrite
```

Build-based seed path:

```bash
python scripts/seed_kb_mvp.py --mode build
python scripts/seed_kb_mvp.py --mode run-build --run-items 5
```

Real-solver config path:

```bash
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver
python scripts/seed_kb_mvp.py --mode run-build --config-id <real_config_id> --run-items 1
```

`build` creates a normal spot pack, batch solve job, and knowledge-base build. `run-build` reuses that build and runs the shared batch solver for a bounded number of items.

## Inventory

```text
GET /knowledge-base/seed/inventory
```

Shows generated seed capacity and stored seed solution counts.

## Important

This seed pack currently uses `fake_external_solver` unless configured otherwise. It validates the full application path:

```text
JSON -> normalized spot -> library solution -> categorized answer
```

It is not yet true GTO. Real GTO quality depends on replacing demo solutions with real solver output in later phases.

For future growth, prefer build-based seed mode. Direct `solve` is only a local smoke shortcut because it bypasses spot pack, batch, and KB build tracking.

## Verification

After seeding enough spots, this should return `ready / library`:

```bash
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_ready.json
```

## Still Not Supported

- Wide preflop coverage.
- ICM solutions.
- Real solver batch production by default.
- Multiway spots.
- Automatic quality promotion from demo to real solver.
