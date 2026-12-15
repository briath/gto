# Phase 155 - Mass Fill Plan Runner

Goal: make knowledge-base growth repeatable across multiple seed configs.

Implemented:

- Mass fill reports now include a `plan` section.
- The plan marks each seed config as `not_started`, `in_progress`, `blocked_failed`, or `complete`.
- The plan exposes the next actionable config and action: `create_build`, `continue_solving`, `inspect_failures`, or `done`.
- `scripts/kb_mass_fill_status.py` prints the next action in human output and includes the plan in JSON output.
- Added `scripts/run_mass_seed_fill_plan.ps1` to run a sequence of seed configs in order.
- Tests cover plan selection and report integration.

Default fill order:

1. `config/kb_seed/btn_vs_bb_flop_mass_1000.json`
2. `config/kb_seed/btn_vs_bb_flop_mass_next_1000.json`
3. `config/kb_seed/btn_vs_bb_flop_mass_deep_1000.json`

Example:

```powershell
.\scripts\run_mass_seed_fill_plan.ps1 -RunItems 100 -ChunksPerConfig 10 -MaxPasses 1 -LogPath reports\mass_seed_fill_plan.log
```

Operational note:

- Do not start this while another mass fill process is already running against the same configs.
- Use `scripts/kb_mass_fill_status.py --strict-db --json` before starting long runs.
