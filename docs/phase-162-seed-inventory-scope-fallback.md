# Phase 162 - Seed Inventory Scope Fallback

Goal: keep seed inventory stable after build coverage JSON is recalculated.

Implemented:

- Seed inventory now matches builds by `knowledge_base_build.scope_id` when `coverage_json.seed_scope_id` is missing.
- Added a regression test for recalculated coverage JSON.

Why this matters:

- Build coverage can be overwritten by later inventory/coverage jobs.
- Long-running fill status must still find the active build and continue from existing queued items.
