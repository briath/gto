# Solver Scope Map

This file tracks what a real poker solver should eventually calculate and what this project currently implements.

## Full Long-Term Solver Goals

A mature GTO Wizard-like solver layer should eventually support:

- Preflop spots: opens, calls, 3-bets, 4-bets, jams, blind defense.
- Postflop spots: flop, turn, river across many boards and action histories.
- Position families: BTN vs BB, SB vs BB, CO vs BTN, BB vs UTG, and more.
- Stack depths: shallow, medium, deep, tournament and cash configurations.
- Tournament stages: early stage, middle stage, bubble, ITM, final table.
- EV modes: chipEV, ICM EV, bounty/PKO adjustments later.
- Heads-up and eventually selected multiway spots.
- Range-aware strategy: full ranges for each player, not only hero hand.
- Bet trees: multiple bet sizes, raises, all-in branches, future-street runouts.
- Outputs: action frequencies, EV per action, combo strategy, node strategy, exploitability/error metrics.

## Implemented Before Phase 4

- Manual NLHE situation input.
- Legal action calculation.
- Mock EV/frequency analysis.
- SQLite analysis cache.
- Queued solve jobs without execution.
- Solver adapter skeleton.

## Phase 4 Implemented Scope

Phase 4 implements a production-shaped solver pipeline using a fake external solver process.

Supported now:

- Game: NLHE.
- Players: heads-up only.
- Street: flop only.
- EV mode: chipEV only.
- Board cards: exactly 3.
- Hero cards: exactly 2.
- Ranges: default placeholder IP/OOP ranges.
- Bet tree: default simplified sizes.
- Solver execution: external process adapter calling `apps/api/solver_bins/fake_solver.py`.
- Cache: solver results overwrite mock cache for the same normalized spot.

Not supported yet:

- Real TexasSolver/postflop-solver integration.
- Preflop solving.
- Turn/river solving.
- ICM, ITM, bubble, final table, PKO logic.
- Multiway spots.
- User-configurable ranges.
- Full combo matrix output.

## Phase 6 Implemented Scope

Phase 6 wires the first real-solver smoke path.

Supported now:

- TexasSolver-style console execution through `REAL_SOLVER_COMMAND`.
- Per-run folders with command input, stdout, stderr, and JSON output artifacts.
- Smoke command for validating a configured solver binary.
- Conditional real-solver tests via `RUN_REAL_SOLVER_TESTS=true`.
- Safe fallback to `fake_external_solver` when no real binary is configured.

Still not supported:

- Bundled TexasSolver Windows binary.
- Automatic C++ build of TexasSolver.
- Full real TexasSolver JSON schema parser beyond the current fixture-shaped result.
- Long-running solver worker pool and progress streaming.

## Phase 90 Implemented Scope

Phase 90 adds the first realtime capture session loop.

Supported now:

- Start/stop/list/read capture sessions through API endpoints.
- Timed screenshot capture using the saved capture profile.
- Per-tick OCR region testing and card recognition.
- Automatic text assembly for the decision inbox.
- Optional auto-send of each tick into `/decision/inbox`.
- UI controls on the capture calibration page for realtime sessions.

Still not supported:

- Persistent session state after API restart.
- WebSocket progress streaming.
- Fully reliable OCR/card recognition without user calibration.
- Direct online poker client integration.

## Phase 91 Implemented Scope

Phase 91 connects realtime capture to the decision pipeline.

Supported now:

- Capture tick parsing through the situation parser.
- Tick-level `decision_status`, parsed situation, missing fields, and warnings.
- Optional advisor recommendation for valid parsed situations.
- Manual `POST /capture/sessions/{session_id}/tick` endpoint.
- UI display for parse confidence, missing fields, and best action.

Still not supported:

- Guaranteed high-confidence recommendation for every captured table state.
- Solver-grade result unless the exact/similar solved spot exists in the knowledge base.
- Persistent realtime tick history.
- WebSocket streaming of tick/advisor progress.

## Phase 92 Implemented Scope

Phase 92 adds realtime tick history and review.

Supported now:

- Stored tick events for realtime capture sessions.
- History endpoints for all ticks and per-session ticks.
- Detail endpoint for a single tick.
- Review endpoint with statuses for region, template, parser, solution, accepted, and ignored outcomes.
- Automatic review reasons based on missing fields, warnings, parser/advisor state.
- UI history panel with filters and quick review actions.

Still not supported:

- Dedicated high-volume tick-history table.
- Automatic retraining or template update from corrected review data.
- Long-term retention policies for screenshots and artifacts.

## Phase 93 Implemented Scope

Phase 93 adds a feedback loop for corrected capture ticks.

Supported now:

- Corrected review fields for text, cards, situation, expected action, and quality label.
- Replay endpoint for corrected tick data.
- Correction diff with missing-field, confidence, validity, and best-action changes.
- Feedback task creation from reviewed ticks.
- Feedback task listing and status updates.
- UI controls for replaying corrections and closing generated tasks.

Still not supported:

- Automatic conversion of corrected examples into parser unit tests.
- Automatic card-template generation from review corrections.
- Dedicated product-grade task tracking table.

## Phase 94 Implemented Scope

Phase 94 adds regression cases from corrected capture feedback.

Supported now:

- Create regression cases from reviewed ticks.
- List and filter capture regression cases.
- Run one regression case and batch run matching cases.
- Store regression run reports.
- UI controls for creating and running regression cases.

Still not supported:

- Dedicated regression database tables.
- Full image-level replay for card/template regression.
- Automatic source-code test generation from regression cases.

## Phase 95 Implemented Scope

Phase 95 adds regression dashboard and quality gates.

Supported now:

- Regression inventory with case counts, tags, run counts, pass rate, failed and unrun cases.
- Quality gate with pass/warning/fail checks and recommendations.
- Regression failure summary with suggested fixes.
- UI dashboard for gate status, pass rate, counts, failures, and run controls.

Still not supported:

- User-editable quality gate thresholds.
- Dedicated analytics tables for long-term regression history.
- CI integration that automatically blocks changes on gate failure.

## Phase 96 Implemented Scope

Phase 96 exports capture regression cases to repository fixtures.

Supported now:

- Export regression cases to JSON fixture files.
- CLI export script.
- Pytest fixture runner for exported capture regression cases.
- UI export button in the regression dashboard.

Still not supported:

- Automatic git staging/commit of exported fixtures.
- Full image replay for card regressions.
- CI workflow that runs exported fixtures automatically.

## Phase 97 Implemented Scope

Phase 97 adds a local/CI quality gate entrypoint.

Supported now:

- Python quality gate script for capture regression fixtures.
- Optional API quality gate integration.
- JSON and Markdown reports.
- PowerShell wrapper for Windows.
- Unit tests for status/report logic.

Still not supported:

- Hosted CI configuration files.
- Automatic backend startup for API gate mode.
- Historical trend charts from generated reports.

## Phase 98 Implemented Scope

Phase 98 adds CI workflow and pre-change safety automation.

Supported now:

- PowerShell quality shortcut with quick/api/strict modes.
- GitHub Actions capture quality gate workflow template.
- Pre-change checklist for parser, card recognition, OCR, and capture changes.
- Agent policy for risky capture files.
- Local report directory convention with generated reports ignored by git.

Still not supported:

- Automatic backend startup inside the quality script.
- Required branch protection using the workflow.
- Long-term report trend storage.

## Phase 16 Implemented Scope

Phase 16 adds a batch runner for building a saved solution library.

Supported now:

- Batch jobs from saved spot definitions and solver config versions.
- Per-item status tracking: queued, running, done, failed, skipped.
- Batch counters for total, queued, running, done, failed, and skipped items.
- Duplicate protection through `skip_existing`.
- Synchronous batch execution through `/batch-solve/{batch_id}/run`.
- Solution records written back to the spot library.
- Basic Russian UI panel for creating and running small batches.
- PowerShell helper script: `scripts/run_batch_solve.ps1`.

Still not supported:

- Long-running background worker service.
- Pause/resume/cancel controls.
- Progress streaming.
- Automatic spot pack generation.
- Distributed solver workers.

## Phase 17 Implemented Scope

Phase 17 adds the first background-worker layer for batch solving.

Supported now:

- CLI worker: `python -m app.workers.batch_worker`.
- PowerShell worker helper: `scripts/run_batch_worker.ps1`.
- One-shot and polling worker modes.
- Batch pause, resume, cancel, and retry-failed API endpoints.
- Worker metadata per item: worker id, attempt count, lock time, heartbeat time.
- Batch progress metrics: percent complete, items per minute, estimated remaining time, last processed spot.
- UI controls for pause/resume/cancel/retry and a progress bar.

Still not supported:

- Distributed queue backend.
- True concurrent solver worker pool across multiple machines.
- Continuous heartbeat while a long external solver process is running.
- Full item-detail UI with filters.
- Generated spot packs.

## Phase 18 Implemented Scope

Phase 18 adds generated spot packs that feed the batch solver worker.

Supported now:

- Spot pack tables and API.
- Board texture classification and deterministic flop generation.
- Hero hand bucket classification and deterministic hand selection.
- Generated BTN vs BB heads-up flop spots.
- Pack-to-batch creation with existing `skip_existing` behavior.
- UI Spot Pack Builder with texture, bucket, stack, pot, and count controls.

Still not supported:

- Preflop pack generation.
- Turn and river runout pack generation.
- Position families beyond BTN vs BB.
- Full poker hand evaluator quality for every bucket edge case.
- Pack templates, item preview filters, and large library scheduling.

## Phase 19 Implemented Scope

Phase 19 expands spot pack generation with templates, preview, filtering, and quality reports.

Supported now:

- Spot pack templates endpoint and UI selector.
- Pack preview endpoint that does not persist data.
- Position families: BTN vs BB, SB vs BB, CO vs BTN, BB vs UTG.
- Stack presets in UI.
- Filtered batch creation by board tags and hero tags.
- Pack quality endpoint with tag distributions and solved/batchable counts.
- Additional hero buckets: overcards, gutshot, open-ended straight draw, backdoor draws, nut flush draw, second/third pair, no made hand.

Still not supported:

- Turn/river pack generation.
- Full item browser with pagination.
- Solver-grade poker evaluator for all bucket edge cases.
- Automatic large-scale scheduling across many templates and stack depths.

## Phase 20 Implemented Scope

Phase 20 extends spot packs to turn and river runouts.

Supported now:

- Runout classification for blank, brick, overcard, flush-completing, straight-completing, pairing, low, broadway, and same-suit cards.
- Turn and river spot pack generation.
- Turn/river templates for BTN vs BB runout study.
- Generic heads-up spot builder for flop, turn, and river.
- Spot pack item browser endpoint with pagination-style limit/offset.
- Filters by board tag, hero tag, runout tag, and street.
- Quality report runout and street distributions.
- UI controls for street, runout textures, runout count, and item browsing.

Still not supported:

- Full action-line/node-path templates.
- Realistic previous-street action histories.
- Full item browser pagination controls in UI.
- Preflop pack generation.

## Phase 21 Implemented Scope

Phase 21 adds action-line templates and node-path tags.

Supported now:

- Action-line template registry and API.
- Generation with `action_line_template_id`.
- Preview metadata: node path, action-line tags, pot size, current bet, acting position.
- Spot pack item tags include `action_line` and `node_path`.
- Quality report includes action-line and node-path distributions.
- Batch filters by action-line tags and exact node path.
- UI action-line selector and action-line batch filter.

Still not supported:

- Full solver tree import as action-line templates.
- Rich multi-action UI node browser.
- Automatic range narrowing from arbitrary action histories.

## Phase 22 Implemented Scope

Phase 22 adds range-profile templates tied to generated study nodes.

Supported now:

- Range-profile registry and API.
- Filters by street, position family, and action-line tag.
- Generation with `range_profile_id`.
- Preview metadata: range profile id, name, and tags.
- Spot pack item tags include `range_profile`, `range_profile_name`, and `range_profile_tags`.
- Quality report includes range-profile distribution.
- Batch filters by range-profile id.
- Saved packs with a range profile use a derived solver config whose IP/OOP ranges come from that profile.
- UI range-profile selector and range-profile batch filter.

Still not supported:

- Automatic GTO range reconstruction after arbitrary actions.
- Suit-specific or combo-specific node ranges.
- Solver-imported exact node ranges.
- Tournament-stage, ICM, PKO, or stack-distribution-aware range profiles.

## Phase 23 Implemented Scope

Phase 23 adds searchable solution-library browsing by node context.

Supported now:

- `/spot-library/search` endpoint.
- Filters by street, position family, board tags, hero tags, runout tags, action-line tags, exact node path, range-profile ids, solved status, and quality status.
- Pagination through `limit` and `offset`.
- Search results include board/hero cards, pack/config identity, status, node path, range profile, recommended action, frequency, best EV, top actions, confidence, EV source, and quality status.
- Unsolved generated pack items can be found before a solution exists.
- Saved `done` and `failed` solutions are summarized when present.
- UI solution-library browser with registry-backed action-line and range-profile filters.

Still not supported:

- SQL JSON indexes for large databases.
- Similar-board or similar-node search.
- Side-by-side solver config comparison.
- Full solution-detail drilldown UI.

## Phase 24 Implemented Scope

Phase 24 adds detailed solution viewing.

Supported now:

- Solved solution detail endpoint: `/spot-library/solutions/{solution_id}/detail`.
- Unsolved/generated spot detail endpoint: `/spot-library/spots/{spot_id}/detail?config_id=...`.
- Detail response includes parsed spot, situation, config settings, solution, analysis, pack context, status, recommended action, all action evaluations, quality status, EV source, node path, range profile, and run directory.
- Frontend solution detail panel.
- Search result rows can open solved or unsolved node details.

Still not supported:

- Side-by-side solver config comparison.
- Visual solver tree viewer.
- Embedded range matrix in solution details.
- AI-generated strategic explanation.

## Phase 25 Implemented Scope

Phase 25 adds solver-config comparison and study marks.

Supported now:

- `/spot-library/compare` endpoint.
- Solved vs solved and solved vs unsolved config comparison.
- Action deltas by action type and amount.
- Study mark storage with `review`, `hard`, `mistake`, and `favorite`.
- Study mark create/list/delete endpoints.
- Detail panel compare config selector.
- Detail panel comparison deltas.
- Detail panel study note and mark buttons.

Still not supported:

- More than two configs in one comparison.
- Range-matrix strategy deltas.
- Spaced repetition scheduling.
- User accounts or cloud sync.

## Phase 26 Implemented Scope

Phase 26 adds a review queue and simple study drill actions.

Supported now:

- Study marks have status, review count, last reviewed timestamp, and next review timestamp.
- SQLite-safe column additions for existing local databases.
- `/study-review/queue` endpoint.
- `/study-review/{mark_id}/action` endpoint.
- Review actions: done, again, later, archive.
- Queue items include full solution detail context.
- Queue ordering prioritizes due mistakes, hard spots, review spots, then favorites.
- UI review queue panel with filters, progress counts, detail opening, and action buttons.

Still not supported:

- SM-2 or advanced spaced repetition.
- Calendar/statistics view.
- Automatic leak detection.
- AI coach explanations.

## Phase 27 Implemented Scope

Phase 27 adds a study progress dashboard.

Supported now:

- `/study-review/progress` endpoint.
- Filters by mark type, status, and date range.
- Counts for total, open, due, done, snoozed, archived, reviewed, and average review count.
- Distributions by mark type, status, street, position family, action line, range profile, board tags, and hero tags.
- Daily review counts from `last_reviewed_at`.
- Top due items with full detail context.
- UI `StudyProgressPanel`.

Still not supported:

- Chart library visualizations.
- Streaks/goals.
- Spaced repetition scoring.
- Automated leak detection.

## Phase 28 Implemented Scope

Phase 28 adds review analytics and a first leak breakdown.

Supported now:

- Review action event log in `study_review_events`.
- Every `done`, `again`, `later`, and `archive` review action is logged.
- `/study-review/progress` period modes: all time, today, last 7 days, last 30 days, and custom date range.
- Period action counts: reviewed, again, later, done, and archive.
- Simple rates: again rate, hard/mistake share, and due/open ratio.
- Leak breakdown by street, action line, and range profile.
- Russian `StudyProgressPanel` with period filters, trend cards, daily review counts, top due items, and leak groups.

Still not supported:

- Weighted leak scoring from EV loss.
- Automatic drill recommendations based on leak groups.
- Goal/streak analytics.
- Chart library visualizations.

## Phase 29 Implemented Scope

Phase 29 adds personalized drill recommendations.

Supported now:

- `/study-review/drills/recommendations` endpoint.
- Drill priority score based on mark type, due status, review count, recent `again` actions, and leak group membership.
- Archived marks are excluded from drills.
- Done marks are excluded by default and can be included explicitly.
- Filters by period, mark types, streets, action lines, and range profiles.
- Recommendation reason text in Russian.
- Reason summary for the returned session.
- UI `DrillRecommendationsPanel` with session size, priority score, reason, context, and detail opening.

Still not supported:

- Interactive quiz mode.
- EV-loss weighted priority.
- Automatic new spot-pack generation for weak groups.
- AI coach explanations for individual mistakes.

## Phase 30 Implemented Scope

Phase 30 adds drill session mode.

Supported now:

- Saved drill sessions in `drill_sessions`.
- Stable session items in `drill_session_items`.
- Create drill session from recommendation request.
- Restore session by `session_id`.
- Current pending item tracking.
- Answer item with selected action and optional amount.
- Grade against saved solver recommended action.
- Skip item.
- Session summary with answered, pending, skipped, correct, incorrect, ungraded, and accuracy.
- UI `DrillSessionPanel` for one-spot-at-a-time training.
- Review action buttons after answer reveal.

Still not supported:

- Full quiz history dashboard.
- EV-loss weighted answer scoring.
- Automatic mistake mark creation from wrong answers.
- AI coach explanation of mistakes.
- Keyboard shortcuts and advanced drill UX.

## Phase 31 Implemented Scope

Phase 31 adds Real Answer mode.

Supported now:

- `/real-answer` endpoint.
- Normalize manual situation into `spot_id`, `config_id`, and `solution_id`.
- Exact lookup in saved solution library.
- Decision cache lookup.
- Optional solver job queue when no ready answer exists.
- Optional mock fallback with explicit warning.
- Unsupported guard for non-heads-up, preflop, or board-card mismatch spots.
- UI `RealAnswerPanel` attached to the current manual situation.

Still not supported:

- Similar spot matching.
- Waiting for solver completion inside `/real-answer`.
- Preflop real-answer mode.
- Multiway real-answer mode.
- Large precomputed GTO knowledge base.

## Phase 32 Implemented Scope

Phase 32 adds similar spot matching.

Supported now:

- Rule-based matcher in `app.core.spot_matching`.
- New Real Answer status/source: `similar` / `similar_library`.
- Similarity score, matched ids, reasons, and warnings.
- Matching by street, position family, action line, board texture, hero bucket, stack, pot, solver kind, and settings hash.
- `allow_similar`, `queue_if_similar`, and `min_similarity` request controls.
- UI display for similar answer metadata and warnings.

Still not supported:

- Learned embeddings or nearest-neighbor index.
- Preflop matching.
- Multiway matching.
- EV-loss confidence.
- Advanced bet-tree/node compatibility scoring.

## Phase 34 Implemented Scope

Phase 34 adds a fast recommendation layer on top of Real Answer.

Supported now:

- `/real-answer` includes a normalized `recommendation` object for library, cache, similar, and fallback answers.
- Recommended action includes action type, amount, label, EV in bb, EV delta from best, frequency, profitability, verdict, and plus/minus flags.
- Recommendation metadata includes source, status, exact/similar/fallback flags, similarity score, warning, and source-adjusted confidence.
- Action alternatives are ranked deterministically by verdict, EV, and frequency.
- Russian UI shows "Рекомендация сейчас" with EV, delta, frequency, profit, confidence, and warnings.

Still not supported:

- Confidence based on real exploitability.
- EV-loss thresholds verified against external reference solvers.
- Recommendations for preflop, multiway, ICM, PKO, or final-table spots.
- Real-time screen capture integration.

## Phase 35 Implemented Scope

Phase 35 makes knowledge-base filling real-solver aware.

Supported now:

- Hero-card-specific `spot_id` generation.
- Real Answer solver provenance fields: solver kind, real/demo flags, quality status, and EV source.
- Exact Real Answer lookup prefers real solver solutions over demo/fake solutions for the same spot/settings.
- Similar-solution tie-breaks prefer non-demo solver results.
- Knowledge-base coverage includes solver kind and real/demo source distributions.
- PowerShell scripts for creating and running KB builds.
- UI marks demo/fake answers and shows solver/quality metadata.

Still not supported:

- Automatic deletion/archive flow for old demo builds.
- Fully automated real solver config creation from `.env`.
- Long-running production KB scheduler.
- Large validated real-solver dataset.

## Phase 36 Implemented Scope

Phase 36 proves the first real TexasSolver smoke build.

Supported now:

- Docker-based TexasSolver wrapper starts and passes direct smoke execution.
- `/solver/status` reports the TexasSolver wrapper as configured and available.
- Real KB build `kb_fab686baf11f4a1c` was created for BTN vs BB SRP flop 30bb.
- Four real TexasSolver spots were solved and stored with `failed_count=0`.
- `/real-answer` returns a solved real spot with `source=library`, `solver_kind=texas_solver`, and `is_real_solver=true`.
- Run artifacts are written under `solver_runs/texas_solver_*`.

Still not supported:

- Generated KB nodes currently return `quality_status=warning` and `ev_source=not_available`.
- Full remaining starter scope was not solved yet.
- Docker Desktop/pipe access is still an operational prerequisite.
- EV extraction for generated KB nodes needs a parser/node-path audit before larger runs.

## Phase 37 Implemented Scope

Phase 37 audits and fixes generated KB EV extraction.

Supported now:

- Range-aware hero hand generation for spot packs using a range profile.
- Utility functions for hand class and explicit range membership.
- Parser diagnostics for requested hero combo, combo resolution, and EV unavailable reason.
- Quality warnings include the EV unavailable reason when applicable.
- New range-aware real KB build `kb_e24364c48ba9437d`.
- Four real TexasSolver spots solved with `quality_status=validated` and `ev_source=texas_solver_action_evs`.
- `/real-answer` verified against the new real EV-backed build.

Still not supported:

- Range shorthand expansion such as `22+` or `A2s+`.
- Automatic archival of old non-range-aware build `kb_fab686baf11f4a1c`.
- Full completion of the remaining 20 spots in the range-aware real starter build.

## Phase 38 Implemented Scope

Phase 38 completes the first range-aware real EV-backed starter KB build.

Supported now:

- Build `kb_e24364c48ba9437d` completed at `24/24` solved.
- `failed_count=0`.
- All 24 solved spots have `quality_status=validated`.
- All 24 solved spots have `ev_source=texas_solver_action_evs`.
- All 24 solved spots resolved hero combo and real frequencies.
- `/real-answer` verified exact library answers from first, middle, and last solved items.
- Runtime baseline is about 19 seconds per item on the current local Docker setup.

Still not supported:

- Automatic archiving of demo/warning builds.
- Bigger board coverage beyond this 24-spot starter scope.
- Turn/river real EV-backed datasets.
- Preflop, ICM, PKO, and multiway real solver datasets.

## Phase 39 Implemented Scope

Phase 39 adds database inventory and stricter answer-source priority.

Supported now:

- `/knowledge-base/inventory` summarizes all KB builds and solution counts.
- Builds are classified as `active`, `candidate`, `diagnostic`, or `demo`.
- Active build detection requires completed coverage, validated quality, and real TexasSolver action EVs.
- Current active starter source is `kb_e24364c48ba9437d`.
- Old warning/partial real build `kb_fab686baf11f4a1c` is treated as diagnostic.
- Old fake build `kb_ce32c7a8737141a5` is treated as demo.
- Exact Real Answer lookup now prefers real, validated, EV-backed solutions before lower-quality or demo solutions.
- Similar matching now also prefers real, validated, EV-backed solutions before lower-quality similar answers.
- Knowledge Base UI shows inventory totals, active build ids, source distributions, and warnings.

Still not supported:

- Automatic archive/delete flow for demo and diagnostic builds.
- User-facing build activation switch.
- SQL-level deduplication report with repair actions.
- Large-database indexing and pagination for inventory details.

## Phase 40 Implemented Scope

Phase 40 adds safe KB archive and restore lifecycle controls.

Supported now:

- KB builds have `is_archived` and `archived_at`.
- SQLite startup migration adds archive columns to existing local databases.
- API endpoints:
  - `POST /knowledge-base/builds/{build_id}/archive`;
  - `POST /knowledge-base/builds/{build_id}/restore`.
- Inventory reports `primary_build_id`, `archived_build_ids`, `recommended_archive_build_ids`, and build status counts.
- Real Answer ignores archived-only solutions by default.
- Shared solutions remain usable when they are present in both archived and non-archived builds.
- Knowledge Base UI can archive, restore, and hide/show archived builds.
- Local DB now keeps `kb_e24364c48ba9437d` active and marks `kb_fab686baf11f4a1c` plus `kb_ce32c7a8737141a5` archived.
- Maintenance guide: `docs/kb-maintenance.md`.

Still not supported:

- Physical deletion of archived data.
- Per-user archive state.
- Manual primary-build pinning.
- Bulk archive/restore endpoint.
- Deep repair tools for duplicated or overlapping spot packs.

## Phase 41 Implemented Scope

Phase 41 adds controlled KB expansion planning and a first real smoke-run.

Supported now:

- New expansion scope: `kb_btn_bb_srp_flop_30bb_expansion_v1`.
- Expansion preview endpoint: `POST /knowledge-base/expansion-preview`.
- Duplicate/new/existing/solved/queued/running/failed/skipped guard counts before solving.
- Archived-only solution overlap is detected and does not silently skip new KB work.
- KB build readiness endpoint: `GET /knowledge-base/builds/{build_id}/readiness`.
- Readiness recommendations: `continue`, `pause_and_debug`, `archive_candidate`, `ready_for_activation`.
- UI can preview expansion, run a 3-item smoke, run chunks, and show readiness.
- Real expansion candidate created: `kb_8bc973f2432b4239`.
- Real smoke-run solved 3 new spots with `validated` quality and `texas_solver_action_evs`.
- Real Answer verified an exact answer from the new expansion candidate.

Still not supported:

- Automatic activation of completed expansion candidates.
- Bulk continuation scheduler for the remaining 27 queued expansion spots.
- Full expansion completion beyond the first 3-item real smoke-run.
- Smarter selection of the next most diverse unsolved spots.
- Runtime-aware overnight queue planning.

## Phase 42 Implemented Scope

Phase 42 completes the first expansion candidate while keeping the primary build unchanged.

Supported now:

- Readiness includes `next_action`, `can_continue`, `can_activate`, `blocking_reasons`, and count fields.
- Expansion readiness treats `solved + skipped == planned` as completed when all planned spots are validated and EV-backed.
- Helper script: `scripts/run_kb_candidate_until_pause.ps1`.
- Candidate `kb_8bc973f2432b4239` completed:
  - planned: `54`;
  - solved new: `30`;
  - skipped existing active: `24`;
  - failed: `0`;
  - validated: `54`;
  - EV-backed: `54`;
  - readiness: `ready_for_activation`.
- Real Answer verified exact library answers from new expansion spots.
- Primary build remains `kb_e24364c48ba9437d`.

Still not supported:

- Activating the completed expansion candidate as primary.
- Comparing starter vs expansion before activation.
- Auto-archiving the old active starter after activation.
- Larger position/street expansion beyond this BTN vs BB flop candidate.

## Phase 43 Implemented Scope

Phase 43 activates the completed expansion candidate as the explicit primary KB source.

Supported now:

- KB build lifecycle fields:
  - `is_primary`;
  - `primary_at`;
  - `activated_from_build_id`.
- SQLite migration for primary lifecycle columns.
- Activation endpoint: `POST /knowledge-base/builds/{build_id}/activate`.
- Activation requires readiness `can_activate=true`.
- Archived builds cannot be activated.
- Only one build remains explicit primary after activation.
- Inventory reports explicit `primary_build_id`, `primary_candidate_ids`, and `previous_primary_build_ids`.
- Real Answer prefers solutions that belong to the explicit primary build.
- Active primary switched from `kb_e24364c48ba9437d` to `kb_8bc973f2432b4239`.
- Starter build `kb_e24364c48ba9437d` remains non-archived for rollback/history.

Still not supported:

- Automatic rollback based on monitoring.
- UI comparison report before activation.
- Primary activation audit log table separate from KB build fields.
- Multi-primary profiles for different game scopes.

## Phase 7 Implemented Scope

Phase 7 builds and smoke-tests a real TexasSolver console binary through Docker.

Supported now:

- `third_party/solvers/TexasSolver-console` cloned from the upstream `console` branch.
- Docker builder image for Linux `console_solver`.
- Exported build package under `vendor_bin/texas_solver`.
- Windows PowerShell Docker wrapper for running the Linux binary from the Python backend.
- Real end-to-end smoke run through `app.solvers.smoke_texas_solver`.
- Minimal parser for real TexasSolver root node strategy frequencies.
- Fixture for the real root strategy JSON shape.

Still not supported:

- Native Windows `.exe` build.
- Real EV extraction from TexasSolver JSON.
- User-configurable TexasSolver ranges.
- Full action-history-to-node traversal inside the solved tree.
- Production worker queue for long solver jobs.

## Phase 8 Implemented Scope

Phase 8 improves interpretation of real TexasSolver output.

Supported now:

- Structured parsing of TexasSolver tree JSON action nodes.
- Hero combo frequency extraction from `strategy.strategy`.
- Action history traversal through action-node children.
- Explicit metadata for `has_real_ev`, `has_real_frequencies`, `ev_source`, and `frequency_source`.
- UI displays unavailable EV as `-` instead of fake zero EV.
- Documentation of observed TexasSolver output schema.

Still not supported:

- Real per-action EV extraction.
- Chance-node/future-street runout traversal.
- Full production node matching across arbitrary bet trees.
- User-configurable range construction.

## Phase 9 Implemented Scope

Phase 9 investigates and prepares real EV extraction.

Supported now:

- Source-level map of where TexasSolver computes utility/payoff data.
- Honest distinction between real EV, approximate EV, and unavailable EV.
- Parser contract for future solver EV fields such as `action_evs_bb` and `action_values`.
- EV-based action ranking when real action EV arrays are present.
- Frequency-based action ranking when EV is absent.
- UI badges for `EV солвера`, `EV приближенно`, and `EV недоступен`.

Still not supported:

- C++ TexasSolver patch that emits action EV into `dump_result`.
- Verified post-training EV evaluation pass.
- Real ICM/tournament EV.
- Multiway EV.
- Future-street chance-node EV traversal.

## Phase 10 Implemented Scope

Phase 10 patches the local TexasSolver fork to export real action EV.

Supported now:

- Read-only post-training evaluation mode in `PCfrSolver`.
- `dump_result` includes `strategy.action_evs_bb` at action nodes.
- Docker rebuild exports the patched `console_solver`.
- Real solver smoke path returns `has_real_ev=true`.
- Backend ranks actions by solver EV when available.
- UI shows `EV солвера`.

Still not supported:

- Independent validation against another solver.
- Native Windows TexasSolver binary.
- Preflop solving.
- ICM, ITM, bubble, final table, PKO EV.
- Multiway EV.
- Production-scale precomputed spot library.

## Phase 11 Implemented Scope

Phase 11 adds quality checks around solver answers.

Supported now:

- `quality_status` metadata on analysis results.
- Invariant checks for action count, frequency sum, finite EV/frequency values, recommendation consistency, and broad EV sanity.
- Debug endpoint: `POST /solver/debug/quality-check`.
- Fixture spot set for repeated quality checks.
- Quality report command through `scripts/run_solver_quality.ps1`.
- UI panel showing solver-answer quality diagnostics.

Still not supported:

- External benchmark validation against Pio/GTO+/Simple Postflop.
- Strict EV tolerance fixtures from a trusted commercial/reference solver.
- Full arbitrary-node quality validation beyond the current HU flop scope.

## Phase 12 Implemented Scope

Phase 12 makes solver assumptions configurable.

Supported now:

- User-provided IP/OOP range strings.
- Range token validation before solver execution.
- User-provided flop bet sizes and raise sizes.
- User-provided accuracy, max iterations, and thread count.
- `/solver/analyze` request with `situation + settings`.
- `/solver/validate-settings`.
- Solver settings included in cache keys.
- Solve jobs store solver settings.
- Frontend solver settings editor with presets.

Still not supported:

- 13x13 visual range matrix.
- Shorthand expansion such as `22+` or `A2s+`.
- Per-combo card-specific range editing.
- Automatic tournament-stage range generation.

## Phase 13 Implemented Scope

Phase 13 adds a visual range matrix.

Supported now:

- 13x13 range editor for IP and OOP ranges.
- Weight heatmap for range cells.
- Click-to-cycle hand weights.
- Right-click quick weight painting.
- Text range and matrix synchronization.
- Backend canonical range ordering.
- Cache stability for equivalent range strings.

Still not supported:

- Drag painting.
- Exact combo/suit-specific matrix editing.
- Shorthand expansion such as `22+`.
- Import/export of external solver range files.

## Phase 14 Implemented Scope

Phase 14 adds chance-node traversal for later streets.

Supported now:

- Heads-up flop, turn, and experimental river analysis.
- Flop-root TexasSolver solve with full-board parser traversal.
- Automatic `dump_rounds` minimum by street.
- `chance_node.dealcards` traversal for turn and river cards.
- Metadata `node_path` includes `Chance:<card>` segments.
- Quality checks mark unresolved chance cards as unsupported.

Still not supported:

- Preflop solving.
- Guaranteed arbitrary turn/river tree coverage.
- Production tuning for very large deep JSON dumps.
- Independent validation of later-street EV against another solver.

## Phase 15 Implemented Scope

Phase 15 adds spot-library storage for a future knowledge base.

Supported now:

- Stable spot definitions with `spot_id`.
- Stable solver config versions with `config_id`.
- Solution records keyed by spot/config pair.
- API endpoints for spots, configs, solutions, and saving current analysis.
- UI MVP to save the current result and list recent saved solutions.

Still not supported:

- Batch solving.
- Resumeable large dataset generation.
- Advanced library search/filtering.
- Import/export bundles.

## Phase 44 Implemented Scope

Phase 44 adds post-activation audit and build comparison.

Supported now:

- `GET /knowledge-base/primary-audit`.
- `GET /knowledge-base/builds/{build_id}/compare?other_build_id=...`.
- Explicit check that exactly one primary build is active.
- Validation that the primary build is not archived, has no failures, has no quality warnings, and is fully EV-backed.
- Comparison of current primary against previous primary.
- Coverage deltas for board texture, hero bucket, action line, and range profile.
- Real Answer sample checks for previous-primary and primary-only spots.
- UI controls for primary audit and compare-to-previous.

Current healthy local expectation:

- primary: `kb_8bc973f2432b4239`;
- previous primary: `kb_e24364c48ba9437d`;
- comparison: `primary_superset`;
- shared spots: `24`;
- primary-only spots: `30`;
- previous-only spots: `0`.

Still not supported:

- Automated rollback button after a broken audit.
- Scheduled audit runs.
- Exported audit reports.
- Deep statistical EV-drift comparison between different solver configs.

## Phase 45 Implemented Scope

Phase 45 adds safe rollback and expansion gates.

Supported now:

- `POST /knowledge-base/primary/rollback`.
- Rollback from current primary to its recorded previous primary.
- Rollback reason in the KB event log.
- `GET /knowledge-base/events?limit=...`.
- Event records for build creation, primary activation, primary audit, rollback, and blocked expansion.
- Expansion build creation is blocked when primary audit is `broken`.
- Optional `allow_broken_primary` override on KB build creation.
- UI rollback button.
- UI expansion-gate status.
- UI recent KB events.

Still not supported:

- One-click rollback from the audit response itself.
- Scheduled background audit.
- Full diff report export.
- Fine-grained gate policies per scope family.

## Phase 46 Implemented Scope

Phase 46 adds a next-expansion planner.

Supported now:

- `GET /knowledge-base/coverage-gaps`.
- `GET /knowledge-base/next-expansions`.
- Roadmap registry for additional supported BTN vs BB scopes.
- Priority, risk, estimated total spots, estimated new spots, and estimated solve time per recommendation.
- Gate-aware planning: broken primary audit returns no expansion recommendations.
- UI coverage gap block.
- UI next-expansion recommendation block with preview/create actions.

Current roadmap branches:

- BTN vs BB SRP flop 40bb.
- BTN vs BB SRP flop 20bb.
- BTN vs BB SRP flop c-bet 33 response.
- BTN vs BB SRP turn barrel subset.
- BTN vs BB SRP river barrel subset.

Still not supported:

- Automatic long-running solve scheduling from a recommendation.
- Position-family scopes beyond the currently supported range/profile templates.
- Cost estimates based on measured real solver runtime.
- ICM-aware tournament stage prioritization.

## Phase 47 Implemented Scope

Phase 47 executes the first controlled 40bb expansion smoke.

Supported now:

- 40bb candidate build created from the Phase 46 top recommendation.
- Smoke lifecycle events:
  - `expansion_smoke_started`;
  - `expansion_smoke_passed`;
  - `expansion_smoke_failed`.
- Smoke result validation uses readiness, failed count, quality warnings, and EV-backed completed count.
- Real TexasSolver smoke retry solved `3/48` candidate spots.
- Candidate remains non-primary and cannot activate until fully completed.

Current 40bb candidate:

- build: `kb_8d27eeea8b004a30`;
- scope: `kb_btn_bb_srp_flop_40bb_v1`;
- planned: `48`;
- solved: `3`;
- failed: `0`;
- queued: `45`;
- readiness: `continue`.

Still not supported:

- Automatic chunk continuation after smoke.
- Hard UI lock that prevents large chunks before a passed smoke event.
- Automatic retry with escalated Docker access.
- Activation of partial candidates.

## Phase 48 Implemented Scope

Phase 48 completes the 40bb candidate in controlled chunks.

Supported now:

- Controlled chunk lifecycle events:
  - `expansion_chunk_started`;
  - `expansion_chunk_passed`;
  - `expansion_chunk_failed`;
  - `expansion_completed`.
- PowerShell runner: `scripts/run_kb_controlled_chunks.ps1`.
- Completion event when readiness reaches `ready_for_activation`.
- Mixed-action EV-gap quality check ignores very low-frequency actions below `10%`.

Current 40bb candidate:

- build: `kb_8d27eeea8b004a30`;
- scope: `kb_btn_bb_srp_flop_40bb_v1`;
- planned: `48`;
- solved: `48`;
- failed: `0`;
- validated: `48`;
- EV-backed: `48`;
- readiness: `ready_for_activation`;
- primary: no.

Still not supported:

- Automatic activation after completion.
- Automatic compare/audit decision between 30bb primary and 40bb candidate.
- Runtime-based adaptive chunk sizing.

## Phase 49 Implemented Scope

Phase 49 adds activation decisions for ready builds.

Supported now:

- `GET /knowledge-base/builds/{build_id}/activation-decision`.
- Decision values:
  - `activate_as_primary`;
  - `keep_as_active_branch`;
  - `pause_and_debug`;
  - `not_ready`.
- Cross-branch primary activation is blocked unless `force_cross_branch_activation=true`.
- Ready builds that do not cover the current primary stay as active branches.
- UI can request and display activation decision.
- Real Answer exact routing is tested for 30bb primary and 40bb active branch.

Current decision:

- build: `kb_8d27eeea8b004a30`;
- decision: `keep_as_active_branch`;
- current primary remains: `kb_8bc973f2432b4239`.

Still not supported:

- Named branch registry separate from build rows.
- UI force activation control.
- Branch-specific primary per stack depth or game family.

## Phase 50 Implemented Scope

Phase 50 adds branch-aware coverage and Real Answer provenance.

Supported now:

- `GET /knowledge-base/branches`.
- Branch keys based on position family, street, stack depth, and action line.
- Real Answer fields:
  - `branch_key`;
  - `branch_build_id`;
  - `branch_usage_status`.
- Branch resolution by exact solution/build membership.
- UI coverage branch dashboard.
- UI Real Answer branch provenance.

Current branches:

- `BTN_vs_BB:flop:30bb:check_to_ip_single_raised_pot` from primary `kb_8bc973f2432b4239`.
- `BTN_vs_BB:flop:40bb:check_to_ip_single_raised_pot` from active branch `kb_8d27eeea8b004a30`.

Still not supported:

- User-defined branch aliases.
- Branch-specific primary routing by stack depth family.
- Branch pruning/merge tools.

## Phase 51 Implemented Scope

Phase 51 adds branch-aware spot input preview before Real Answer.

Supported now:

- `POST /knowledge-base/branch-match-preview`.
- Preview uses the same situation/settings payload as Real Answer.
- Exact branch detection for solved primary and active-branch spots.
- Similar branch suggestion when the exact stack branch is missing.
- Clear unsupported/missing/queued-or-unsolved statuses.
- UI button in Real Answer panel to check the branch route before requesting the answer.

Still not supported:

- Editable branch aliases in the preview.
- Automatic new-branch creation from the preview response.
- Weighted similarity scoring between branches beyond current shape matching.

## Phase 52 Implemented Scope

Phase 52 turns branch preview into an actionable route decision.

Supported now:

- `POST /knowledge-base/spot-route-decision`.
- Route values:
  - `use_exact_answer`;
  - `use_active_branch_answer`;
  - `queue_exact_solve`;
  - `use_similar_with_warning`;
  - `create_branch_candidate`;
  - `unsupported`.
- Confidence labels for the route.
- Primary and secondary action hints for the UI.
- Candidate branch draft for missing/nearby coverage.
- Optional exact solve job creation when the route is `queue_exact_solve` and `auto_queue=true`.
- UI route panel in Real Answer.

Still not supported:

- One-click branch creation from the draft.
- Long-running solve progress in the route panel.
- Branch scoring with numeric distance between stack depths/action lines.

## Phase 53 Implemented Scope

Phase 53 makes route decisions executable.

Supported now:

- `POST /knowledge-base/spot-route-action`.
- Route action validation by recalculating the current route first.
- Actions:
  - `get_real_answer`;
  - `queue_exact_solve`;
  - `use_similar_with_warning`;
  - `create_branch_candidate`;
  - `show_unsupported`.
- Unified action response with decision, answer, job, or candidate branch draft.
- UI buttons for route-specific actions in the Real Answer panel.

Still not supported:

- Creating a real KB build directly from `create_branch_candidate`.
- Running queued jobs inline from the route panel.
- Persisting route-action audit events.

## Phase 54 Implemented Scope

Phase 54 persists branch candidates as an expansion backlog.

Supported now:

- `knowledge_base_branch_candidates` table.
- `POST /knowledge-base/branch-candidates`.
- `GET /knowledge-base/branch-candidates`.
- `GET /knowledge-base/branch-candidates/{candidate_id}`.
- `PATCH /knowledge-base/branch-candidates/{candidate_id}`.
- Deduplication by position family, street, stack depth, and action line.
- `create_branch_candidate` route action saves a backlog candidate.
- UI displays branch candidates in the Knowledge Base panel.

Still not supported:

- Promoting a candidate into a generated spot pack/build.
- Candidate-specific quality estimates.
- Candidate voting/approval workflow.

## Phase 55 Implemented Scope

Phase 55 previews branch candidate promotion into a generated spot pack.

Supported now:

- `POST /knowledge-base/branch-candidates/{candidate_id}/promotion-preview`.
- Candidate-to-spot-pack request mapping.
- Config-aware preview generation.
- Promotion warnings for rejected/promoted/unknown/unsupported candidates.
- `can_promote` gate before a real build is created.
- UI button to preview candidate promotion from the Knowledge Base panel.

Still not supported:

- Actual candidate promotion into a KB build.
- Editing generated preview parameters from the candidate UI.
- Automatic priority changes based on preview quality.

## Phase 56 Implemented Scope

Phase 56 promotes branch candidates into real KB builds.

Supported now:

- `POST /knowledge-base/branch-candidates/{candidate_id}/promote`.
- Candidate promotion creates spot pack, batch solve job, and KB build.
- Candidate status becomes `promoted`.
- Candidate stores `promoted_build_id`.
- Idempotent repeated promotion returns the existing build.
- Optional `auto_run=true` starts the promoted build with limited `max_items`.
- UI `Promote to build` button after promotion preview.

Still not supported:

- Promoting directly to active branch.
- Editing promotion parameters in the UI before build creation.
- Auto-activation after solve completion.

## Phase 57 Implemented Scope

Phase 57 adds candidate build workflow controls.

Supported now:

- `GET /knowledge-base/branch-candidates/{candidate_id}/build-status`.
- `POST /knowledge-base/branch-candidates/{candidate_id}/build-run`.
- `GET /knowledge-base/branch-candidates/{candidate_id}/activation-decision`.
- Next-action guidance for promoted candidate builds.
- Run modes: `smoke`, `chunk`, `full`.
- Candidate workflow UI with smoke/chunk/full/status/activation controls.

Still not supported:

- Automatic activation after candidate readiness.
- Candidate build failure drill-down UI.
- Background progress streaming for candidate builds.

## Phase 58 Implemented Scope

Phase 58 adds candidate failure inspection and retry.

Supported now:

- `GET /knowledge-base/branch-candidates/{candidate_id}/failures`.
- `POST /knowledge-base/branch-candidates/{candidate_id}/retry-failed`.
- Failed item details: spot, solution id, attempts, error, board, hero cards, tags.
- Failure recommendations:
  - `no_failures`;
  - `retry_failed`;
  - `inspect_solver_config`;
  - `rebuild_candidate`.
- Retry failed items with optional immediate chunk run.
- UI failure panel with retry controls.

Still not supported:

- Full solver log drill-down per failed item.
- Bulk candidate rebuild from failure patterns.
- Automatic solver config repair suggestions.

## Phase 59 Implemented Scope

Phase 59 adds editable candidate promotion parameters.

Supported now:

- Promotion preview overrides:
  - `name`;
  - `pot_bb`;
  - `board_textures`;
  - `hero_buckets`;
  - `runout_textures`;
  - `max_boards`;
  - `hands_per_board`;
  - `max_runouts_per_board`;
  - `action_line_tags`;
  - `range_profile_id`.
- Promote endpoint uses the same overrides.
- Invalid empty required lists return validation errors.
- UI candidate promotion editor controls pack size before build creation.

Still not supported:

- Saving promotion editor presets.
- Per-candidate default override persistence.
- Visual board/hero bucket pickers.

## Phase 60 Implemented Scope

Phase 60 adds candidate promotion presets.

Supported now:

- `GET /knowledge-base/branch-candidate-promotion-presets`.
- Built-in promotion presets:
  - `smoke`;
  - `small`;
  - `standard`;
  - `broad`.
- Promotion preview accepts `preset_id`.
- Candidate promote accepts `preset_id`.
- Preset values are applied before explicit override fields.
- Explicit request overrides win over preset defaults.
- Unknown preset ids return validation errors.
- UI promotion editor can select a preset and then adjust fields manually.

Still not supported:

- User-created persistent presets.
- Per-candidate saved preset preferences.
- Automatic preset recommendation from solver budget.

## Phase 61 Implemented Scope

Phase 61 adds promotion preset recommendations.

Supported now:

- `GET /knowledge-base/branch-candidates/{candidate_id}/promotion-preset-recommendation`.
- Recommendation response with:
  - `recommended_preset_id`;
  - `allowed_preset_ids`;
  - `blocked_preset_ids`;
  - reason and warnings;
  - estimated spot counts for every built-in preset.
- Conservative first recommendation: new candidates start with `smoke`.
- `broad` stays blocked for new candidates.
- Rejected or unsupported candidates block all presets.
- UI can request a recommendation and apply the recommended preset to the promotion editor.

Still not supported:

- ML-based preset selection.
- Per-user solver-budget policies.
- Automatic promotion using the recommended preset.

## Phase 62 Implemented Scope

Phase 62 adds saved candidate promotion plans.

Supported now:

- Candidate rows store:
  - `promotion_preset_id`;
  - `promotion_overrides`;
  - `promotion_notes`.
- `POST /knowledge-base/branch-candidates/{candidate_id}/promotion-plan`.
- Candidate read/list responses include saved promotion plan fields.
- Promotion preview/promote without explicit override fields use the saved plan.
- Explicit preview/promote request fields still win over the saved plan.
- Preset recommendation response includes the saved preset and saved overrides.
- UI can save the current promotion editor as the candidate plan.

Still not supported:

- Promotion plan history/versioning.
- Multi-plan variants per candidate.
- Automatic solve scheduling from saved plans.

## Phase 63 Implemented Scope

Phase 63 adds a candidate plan queue.

Supported now:

- `POST /knowledge-base/branch-candidate-plan-queue`.
- Queue item readiness states:
  - `ready`;
  - `blocked`;
  - `needs_plan`;
  - `already_promoted`.
- Queue action hints:
  - `promote`;
  - `run_build`;
  - `save_plan`;
  - `inspect`.
- Saved promotion plans are previewed against a selected solver config.
- Rejected and promoted candidates are excluded by default.
- Optional `include_promoted` and `include_rejected` request flags.
- UI plan queue block with summary counts and next-action controls.

Still not supported:

- Bulk promote for multiple ready candidates.
- Automatic queue scheduling.
- Queue ownership/assignment for multiple operators.

## Phase 64 Implemented Scope

Phase 64 adds safe bulk actions for the candidate plan queue.

Supported now:

- `POST /knowledge-base/branch-candidate-plan-queue/bulk-action`.
- Bulk actions:
  - `preview_ready`;
  - `promote_ready`;
  - `run_promoted_smoke`.
- Hard bulk limit: 1-25 candidates per request.
- Dry-run preview for ready candidates.
- Bulk promote uses saved candidate promotion plans.
- Bulk promoted smoke runs one smoke item per promoted candidate.
- Per-candidate bulk result status:
  - `planned`;
  - `done`;
  - `skipped`;
  - `failed`.
- KB events for bulk preview, promote, and smoke actions.
- UI bulk controls for plan queue.

Still not supported:

- Bulk full/chunk solving beyond smoke.
- Bulk activation.
- Background bulk scheduler.
- Automatic retry policies for failed bulk items.

## Phase 65 Implemented Scope

Phase 65 adds a safety audit for candidate plan queue bulk actions.

Supported now:

- `POST /knowledge-base/branch-candidate-plan-queue/audit`.
- Audit intended actions:
  - `preview_ready`;
  - `promote_ready`;
  - `run_promoted_smoke`.
- Audit checks:
  - target item presence;
  - blocked candidates;
  - rejected candidate inclusion;
  - duplicate branch shapes;
  - bulk limit safety;
  - promoted conflicts;
  - saved plan presence.
- Audit status: `ok`, `warning`, `blocked`.
- `can_run_bulk` safety gate.
- KB event: `candidate_plan_queue_audit`.
- UI audit controls and check display beside bulk actions.

Still not supported:

- Hard API enforcement requiring audit before bulk.
- Per-user audit approvals.
- Persistent audit snapshots linked to later bulk actions.

## Phase 66 Implemented Scope

Phase 66 adds audit tokens for dangerous candidate plan queue bulk actions.

Supported now:

- Audit response can include:
  - `audit_token`;
  - `audit_token_expires_at`.
- `promote_ready` and `run_promoted_smoke` require a valid audit token.
- `preview_ready` remains token-free because it is a dry run.
- Tokens are in-memory MVP approvals with 15 minute TTL.
- Tokens are one-time use.
- Token validation checks:
  - action;
  - config id;
  - bulk limit;
  - include promoted flag;
  - audit status;
  - queue fingerprint.
- UI disables dangerous bulk buttons until a matching audit token exists.

Still not supported:

- Persistent DB-backed audit tokens.
- Multi-server token sharing.
- User identity binding for audit approvals.

## Phase 67 Implemented Scope

Phase 67 makes candidate plan queue audit approvals persistent.

Supported now:

- DB table `knowledge_base_candidate_audit_approvals`.
- Audit approvals store:
  - token;
  - config id;
  - intended action;
  - include flags;
  - limit;
  - status;
  - queue fingerprint;
  - candidate ids;
  - check statuses;
  - expiry and used timestamps.
- Bulk token validation reads approvals from DB.
- Dangerous bulk actions mark approval `used_at` before execution.
- Tokens survive API restart as long as the DB survives.
- Audit and bulk KB events include approval metadata.

Still not supported:

- User identity binding for approvals.
- Approval history UI.
- Multi-tenant approval policies.

## Phase 68 Implemented Scope

Phase 68 adds audit approval history.

Supported now:

- `GET /knowledge-base/branch-candidate-plan-queue/audit-approvals`.
- Query filters:
  - `limit`;
  - `status`;
  - `intended_action`;
  - `active_only`.
- Approval read model includes:
  - candidate ids;
  - check statuses;
  - queue fingerprint;
  - used/expired/active flags.
- History response includes active/used/expired counters.
- UI can load and filter approval history from the Candidate Plan Queue block.

Still not supported:

- Approval detail drill-down page.
- User attribution for approvals.
- Exportable audit reports.

## Phase 69 Implemented Scope

Phase 69 adds audit approval detail tracing.

Supported now:

- `GET /knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}`.
- Detail response includes:
  - approval;
  - related KB events;
  - bulk KB events;
  - candidate ids;
  - build ids;
  - messages.
- Event lookup links approvals to audit and bulk events via approval token/id metadata.
- Safe metadata parser tolerates malformed event metadata.
- UI can inspect an approval from the approval history list.

Still not supported:

- Dedicated approval detail page route.
- Diff view between audit snapshot and current queue.
- User attribution for approvals and bulk actions.

## Phase 70 Implemented Scope

Phase 70 adds audit approval queue snapshots and detail diffing.

Supported now:

- Audit approvals store a queue snapshot at audit time.
- Approval detail rebuilds the current queue from the original approval parameters.
- Detail response reports:
  - whether the queue changed;
  - the current queue fingerprint;
  - candidate-level diff rows.
- Diff rows can show unchanged, added, removed, readiness changed, updated, and build changed candidates.
- Legacy approvals without snapshots still return a limited candidate-presence diff.
- Candidate Plan Queue UI shows queue changed status and diff messages in approval detail.

Still not supported:

- Dedicated approval detail route.
- Rich side-by-side visual diff table.
- User attribution for approval and bulk action actors.
- Exportable audit reports.

## Phase 71 Implemented Scope

Phase 71 adds a dedicated audit approval detail page.

Supported now:

- Frontend route `/kb/audit-approvals/:token`.
- Approval history links can open a full detail page.
- Page loads existing approval detail API by token.
- Summary block shows approval status, action, config, timestamps, include flags, and fingerprints.
- Usability verdict explains whether the approval can still be trusted.
- Queue diff table supports filters for changed, added, removed, readiness changed, updated, build changed, and unchanged rows.
- Candidate/build summary blocks.
- Related event timeline.
- Loading, not-found, and API error states.

Still not supported:

- Router dependency with nested navigation.
- Candidate/build deep links from the audit detail page.
- Exportable audit report.
- User attribution for audit/bulk actors.

## Phase 72 Implemented Scope

Phase 72 adds KB deep links from audit approval investigations.

Supported now:

- Frontend route `/kb/branch-candidates/:candidateId`.
- Frontend route `/kb/builds/:buildId`.
- Audit approval detail links candidate IDs to candidate detail.
- Audit approval detail links build IDs to build detail.
- Queue diff candidate/build IDs are clickable.
- Event timeline build IDs are clickable.
- Candidate detail page can load build status, failures, activation decision, and run smoke/chunk actions.
- Build detail page can load readiness, activation decision, and run smoke/chunk actions.
- Existing backend candidate/build endpoints are reused.

Still not supported:

- Full router dependency and breadcrumbs.
- Candidate promotion plan editing on the detail page.
- Build failure spot-level deep links.
- Exportable investigation report.

## Phase 73 Implemented Scope

Phase 73 adds breadcrumbs and return context for KB investigation pages.

Supported now:

- Shared `KbBreadcrumbs` frontend component.
- Shared KB link helpers for approval, candidate, and build URLs.
- Query context:
  - `fromApproval`;
  - `fromCandidate`.
- Audit approval detail passes approval context into candidate/build links.
- Candidate detail shows approval context and passes candidate context into build links.
- Build detail shows approval/candidate context when present.
- Long KB IDs are shortened visually while retaining full title text.
- Context-aware back links route to approval, candidate, or analyzer.

Still not supported:

- Full `react-router` route tree.
- Persisted investigation sessions.
- Breadcrumbs across every app route.
- Browser history restoration beyond normal link navigation.

## Phase 74 Implemented Scope

Phase 74 makes branch candidate detail editable.

Supported now:

- Candidate detail can edit candidate metadata:
  - status;
  - priority;
  - reason.
- Candidate detail can save promotion plans:
  - preset;
  - overrides JSON;
  - notes.
- Overrides JSON is validated before API requests.
- Candidate detail loads solver configs and promotion presets.
- Candidate detail can run promotion preview.
- Candidate detail can promote a candidate.
- Promotion result links to the created or existing build.
- Existing candidate operations remain available:
  - build status;
  - failures;
  - activation decision;
  - smoke/chunk run actions.
- Candidate data refreshes after edits and build operations.

Still not supported:

- Full visual override editor.
- Confirmation modal before promote.
- Passing config context from audit approval into candidate detail URL.
- Promotion plan version history.

## Phase 75 Implemented Scope

Phase 75 adds confirmation modals and safety checks for dangerous detail-page actions.

Supported now:

- Shared `ConfirmActionModal` frontend component.
- Candidate promote requires confirmation and typing `PROMOTE`.
- Candidate promote shows safety checks for config, preview, status, and existing build.
- Candidate build run requires confirmation and typing `RUN`.
- Candidate build run checks promoted build, loaded status, readiness, and run mode.
- Build detail run requires confirmation and typing `RUN`.
- Build detail run checks batch, archive state, readiness, and max items.
- Blocked checks disable confirm.
- Existing `isBusy` state prevents double-submit after confirmation.

Still not supported:

- Server-side confirmation token for manual actions.
- Actor attribution for manual confirmations.
- Confirmation history in KB events.

## Phase 76 Implemented Scope

Phase 76 records manual detail-page confirmations as KB events.

Supported now:

- `POST /knowledge-base/manual-action-events`.
- Manual action event types:
  - `candidate_manual_promote_confirmed`;
  - `candidate_manual_build_run_confirmed`;
  - `manual_build_run_confirmed`.
- Backend validation for required candidate/build ids.
- Backend validation for confirmation text:
  - `PROMOTE`;
  - `RUN`.
- Event metadata stores action context, modal checks, confirmation text, approval/candidate context, mode, and max items.
- Candidate detail records manual events before promote and candidate build run.
- Build detail records manual events before build run.
- If manual event recording fails, the dangerous action does not execute.
- Approval detail can include manual events that carry `from_approval`.

Still not supported:

- User identity/actor attribution.
- Server-issued confirmation tokens.
- Separate confirmation audit table.
- Manual event export reports.

## Phase 77 Implemented Scope

Phase 77 adds actor attribution to manual action events.

Supported now:

- Manual action events accept `actor`.
- Actor values are trimmed.
- Empty actor values become `unknown_operator`.
- Actor length is limited to 80 characters.
- Manual event metadata stores actor.
- Default manual event messages include actor.
- Frontend stores operator label in localStorage.
- Candidate detail sends actor for promote and candidate build run confirmations.
- Build detail sends actor for build run confirmations.
- Approval detail event timeline shows actor from event metadata.

Still not supported:

- Authentication-backed identity.
- Role-based action authorization.
- Signed/immutable actor sessions.
- Actor filtering in event history.

## Phase 79 Implemented Scope

Phase 79 adds the first Realtime Decision Advisor layer.

Supported now:

- `POST /decision/recommend` for user-facing "what should I do now?" requests.
- Exact lookup through the existing Real Answer / solution library pipeline.
- Similar solved spot lookup with confidence and warnings.
- Optional exact solve queueing when the spot is missing.
- Optional mock fallback only when explicitly enabled.
- Ranked action output with EV, frequency, EV delta, verdict, and plus/minus flags.
- Confidence levels: high, medium, low, unavailable.
- Normalized spot payload in the response for debugging and future indexing.
- Decision request audit history through `knowledge_base_events`.
- `GET /decision/recent` with actor/status/source filters.
- Russian UI page at `/kb/decision-advisor`.

Still not supported:

- Full natural-language parsing of arbitrary action histories into solver tree nodes.
- Realtime screen capture ingestion.
- Preflop, multiway, ICM, PKO, and final-table exact solver recommendations.
- Learned nearest-neighbor embeddings.
- Authenticated user identity; actor is still an operator label.

## Phase 80 Implemented Scope

Phase 80 adds Smart Situation Input v1 for the Decision Advisor.

Supported now:

- `POST /decision/parse-situation` for deterministic text-to-situation parsing.
- Hero card parsing for spaced and compact cards such as `Ah Kh` and `AhKh`.
- Board parsing after street keywords.
- Position parsing for BTN, SB, BB, CO, HJ, UTG, and MP.
- Stack, pot, and amount-to-call extraction in bb.
- Parser confidence, confidence level, missing fields, warnings, and validation errors.
- Draft audit events through `knowledge_base_events` as `decision_situation_draft_created`.
- Quick text input on `/kb/decision-advisor`.
- Local draft save/restore in the browser.
- Parsed preview and apply-to-form workflow.

Still not supported:

- Full natural-language betting transcript parsing.
- OCR or screen capture ingestion.
- Multiway parsing.
- Chip-to-bb conversion from blind levels.
- LLM-assisted correction suggestions.

## Phase 81 Implemented Scope

Phase 81 adds Situation Inbox v1 as the external input gateway for realtime situations.

Supported now:

- `POST /decision/inbox` for incoming text, structured, or hybrid situations.
- Text inbox items can reuse the Phase 80 parser.
- Structured inbox items accept a complete `PokerSituation`.
- Valid inbox items store normalized spot payload and `spot_id`.
- Inbox events persist through `knowledge_base_events` as `decision_situation_inbox_received`.
- Dedupe by `source + source_ref`, or by fingerprint when `source_ref` is empty.
- `GET /decision/inbox` with source/status filters.
- Decision Advisor UI can send test inbox messages, refresh latest inbox items, and open valid items into the Advisor form.

Still not supported:

- OCR/screen capture itself.
- Auto-recommendation from inbox items.
- Per-table streaming sessions.
- Multiway inbox parsing beyond complete structured payloads.
- Authenticated source identity or signed external input.

## Phase 82 Implemented Scope

Phase 82 adds the first local screen-capture prototype.

Supported now:

- `config/capture.local.example.json` for local capture setup.
- `scripts/capture_to_inbox.py` for screenshot + text -> `/decision/inbox`.
- Screenshot artifacts saved under `captures/`.
- Manual text mode through `--text` and `--text-file`.
- Dry-run mode through `--no-send`.
- Test mode without screen access through `--skip-screenshot`.
- OCR hook placeholder: `extract_text_from_image`.
- Inbox `external_artifacts` in request/response/history.
- Decision Advisor inbox list displays screenshot artifact paths.

Still not supported:

- Real OCR extraction.
- Card/object detection.
- Table window auto-detection.
- Continuous interval capture loop.
- Confidence scoring from image quality.

## Phase 83 Implemented Scope

Phase 83 adds optional OCR text extraction to the local capture bridge.

Supported now:

- OCR config section in `config/capture.local.example.json`.
- Optional Tesseract OCR through `pytesseract`.
- OCR preprocessing with grayscale, scale, optional threshold, and debug image output.
- CLI flags: `--ocr`, `--no-ocr`, `--allow-empty`.
- Text priority: `--text`, then `--text-file`, then OCR.
- Graceful warnings when OCR is disabled, unsupported, or unavailable.
- Inbox artifacts for screenshot, OCR processed image, and OCR result metadata.
- Decision Advisor inbox can show OCR provider, confidence, and text preview.

Still not supported:

- High-quality poker-specific OCR.
- Card/suit recognition by template or detector.
- OCR confidence connected to advisor confidence.
- Continuous capture loop.
- Automatic table region calibration.

## Phase 84 Implemented Scope

Phase 84 adds calibrated region profiles to the local capture bridge.

Supported now:

- Named region profiles in `config/capture.local.example.json`.
- Per-region crop capture from the full screenshot.
- Per-region OCR settings layered over the global OCR config.
- CLI flags: `--regions`, `--no-regions`, and `--region-profile`.
- Text priority now uses manual text, text file, region OCR, then full screenshot OCR.
- Inbox artifacts for `region_capture`, `region_ocr_processed_image`, `region_ocr_result`, and `region_summary`.
- Decision Advisor inbox displays readable summaries for region artifacts.
- Documentation for calibrating table regions in `docs/phase-84-region-calibration.md`.

Still not supported:

- Automatic table window detection.
- Visual card/suit detector.
- Continuous capture loop.
- Profile editor UI.
- OCR confidence connected to final Advisor recommendation confidence.

## Phase 85 Implemented Scope

Phase 85 adds a browser-based calibration UI for capture regions.

Supported now:

- `GET /capture/config` and `PUT /capture/config` for local capture config editing.
- `GET /capture/screenshots` for recent screenshot discovery.
- Safe `GET /capture/screenshots/{filename}` file serving from the captures directory.
- `POST /capture/test-regions` for crop generation and OCR preview.
- Frontend page `/kb/capture-calibration`.
- Screenshot overlay with selectable region rectangles.
- Region editor for id, kind, coordinates, dimensions, OCR toggle, and preprocessing.
- OCR preview table with text, provider confidence, and warnings.
- Documentation in `docs/phase-85-capture-calibration-ui.md`.

Still not supported:

- Drag/resize region boxes with the mouse.
- Multiple persistent profile files.
- Automatic table window detection.
- Card/suit recognition.
- Continuous capture streaming into Advisor.

## Phase 86 Implemented Scope

Phase 86 upgrades the capture calibration page into a visual region editor.

Supported now:

- Drag-to-move region boxes on the screenshot.
- Eight resize handles for the selected region.
- Bounds clamping so regions stay inside the configured screenshot area.
- Keyboard nudge: arrows move, Shift increases step, Alt resizes.
- Preset region creation for hero cards, board, pot, stacks, action text, and dealer button.
- Duplicate selected region.
- OCR test for selected region only or all regions.
- Selected crop preview after OCR test.
- Unsaved changes indicator.
- Documentation in `docs/phase-86-visual-region-editor.md`.

Still not supported:

- Persisting multiple named profile files.
- Undo/redo history.
- Mouse-driven full screenshot region resizing.
- Automatic table window detection.
- Card/suit detector.

## Phase 87 Implemented Scope

Phase 87 adds the first separate card-recognition prototype.

Supported now:

- `POST /capture/recognize-cards` endpoint.
- Card-region crop generation for `kind=cards`, `hero_cards`, and `board`.
- Manual `card_hint` support for calibrated regions.
- Card recognition response with cards, confidence, method, warnings, crop path, and debug metadata.
- Artifacts: `card_region_capture` and `card_recognition_result`.
- Capture Calibration UI button for card checks.
- Card hint editor for card regions.
- Card preview table and selected crop preview.
- Documentation in `docs/phase-87-card-recognition-prototype.md`.

Still not supported:

- Real template matching.
- Real vision/model-based card detector.
- Automatic suit/rank segmentation.
- Feeding recognized cards directly into Decision Advisor without user review.

## Phase 88 Implemented Scope

Phase 88 adds a first template-matching card detector.

Supported now:

- Template folders under `assets/card_templates/ranks` and `assets/card_templates/suits`.
- In-memory template loading and caching.
- Card-region segmentation by expected card count.
- Rank/suit ROI matching using grayscale image similarity.
- Detector config fields: `expected_card_count`, `template_threshold`, `rank_roi`, `suit_roi`, and optional `template_dir`.
- Fallback methods when templates are missing or confidence is low.
- Debug metadata with template counts, segment boxes, scores, threshold, and fallback status.
- Capture Calibration UI fields for expected count, threshold, rank ROI, and suit ROI.
- Documentation in `docs/phase-88-template-card-detector.md`.

Still not supported:

- Automatic ROI discovery.
- Robust segmentation for overlapped/angled cards.
- Multiple poker-room template profiles in the UI.
- ML/vision model detector.
- Direct ingestion of detected cards into Advisor without confirmation.

## Phase 89 Implemented Scope

Phase 89 adds a template capture tool for the card detector.

Supported now:

- `GET /capture/card-templates` to list saved rank/suit templates.
- `POST /capture/card-templates` to save a template crop from a screenshot region and segment.
- `GET /capture/card-templates/{template_type}/{template_key}` to preview saved template images.
- Template validation for rank/suit keys, ROI bounds, segment index, and output directory safety.
- Template cache clear after saving.
- Capture Calibration UI Template Builder with segment, type, key, ROI, save, refresh, and template status.
- Saved template preview with path and dimensions.
- Documentation in `docs/phase-89-template-capture-tool.md`.

Still not supported:

- Visual ROI rectangle editing inside a segment.
- Multiple named template profiles in the UI.
- Bulk template capture wizard.
- Automatic template quality scoring.

## Phase 99 Implemented Scope

Phase 99 hardens the capture quality gate developer experience.

Supported now:

- Dry-run mode for capture quality gate planning.
- Strict fixture mode through `--require-fixtures`.
- More detailed Markdown/JSON reports with fixture stdout, API checks, failures, options, and generated time.
- Friendlier PowerShell wrappers for local quick/API/strict checks.
- CI dry-run step, report artifact wildcard upload, and workflow concurrency.
- Quickstart documentation for local and CI-style usage.

Still not supported:

- Automatically starting the API server for strict local checks.
- Making exported fixture corpora mandatory in CI by default.
- Posting quality summaries directly into pull requests.

## Phase 100 Implemented Scope

Phase 100 adds the first stable end-to-end advice contract.

Supported now:

- `POST /decision/advice` for situation-to-advice responses.
- Unified `DecisionResponse` with best action, action options, source, confidence, warnings, and next steps.
- Russian source labels, short summary, and longer explanation.
- Action categories for best, plus-EV, mixed, minus-EV, and unavailable actions.
- Decision Advisor UI uses the stable advice endpoint.
- Regression coverage for exact library answer, missing solution, and mock fallback.
- Documentation in `docs/decision-contract.md` and `docs/how-to-get-advice.md`.

Still not supported:

- Massive precomputed GTO database coverage.
- Exact answer for every possible poker situation.
- Full tournament ICM/PKO/final table logic.
- Realtime poker-room overlay or automated action execution.
- Treating fallback or similar-library answers as exact GTO.

## Phase 101 Implemented Scope

Phase 101 adds a dedicated quality gate for the `/decision/advice` contract.

Supported now:

- Advice smoke fixture folder.
- Pytest runner for advice fixtures.
- Fixture exporter script.
- `scripts/run_advice_quality_gate.py` with dry-run, fixture-only, API smoke, reports, and strict fixture mode.
- `scripts/quality_advice.ps1` local wrapper.
- GitHub Actions workflow for advice quality.
- UI smoke checklist and quality gate documentation.

Still not supported:

- Similar-library fixture coverage.
- Automatic seeding for live API exact-library smoke cases.
- Visual regression screenshots for Decision Advisor.
- Pull request comments with advice quality report summaries.

## Phase 102 Implemented Scope

Phase 102 adds `similar_library` coverage for the advice contract.

Supported now:

- `similar_solution` advice smoke fixture.
- Fixture runner can seed a different solved spot through `setup_solution.situation`.
- Similar advice checks for matched spot, matched solution, and similarity score.
- Advice quality reports include setup-dependent API skip counts and case ids.
- Dry-run reports distinguish API-smoke cases from setup-dependent skipped cases.
- Fixture exporter supports `--setup-dependent`.

Still not supported:

- Live API database seeding for setup-dependent advice fixtures.
- Multiple similarity quality tiers in the smoke suite.
- Browser screenshot regression for similar-answer warnings.

## Phase 103 Implemented Scope

Phase 103 adds seeded live API smoke for setup-dependent advice fixtures.

Supported now:

- Debug-only `POST /debug/advice-fixture-seed` endpoint.
- Seed endpoint gated by `ENABLE_DEBUG_ADVICE_SEED=true`.
- Typed seed request/response schemas.
- Advice quality gate `--seed-setup-fixtures` mode.
- PowerShell wrapper `-SeedSetupFixtures`.
- Seed counts and seed failures in advice quality reports.
- Optional workflow-dispatch seeded live smoke in CI.
- Tests for disabled seed endpoint, exact seed, similar seed, seed success, and seed failure.

Still not supported:

- Automatic cleanup of seeded records in a long-running live database.
- Authenticated debug tooling.
- Running seeded live smoke on every pull request by default.

## Phase 104 Implemented Scope

Phase 104 makes seeded live advice smoke cleanup-aware.

Supported now:

- Debug-only `POST /debug/advice-fixture-cleanup` endpoint.
- Seed metadata on fixture-created solution records.
- Safety checks before cleanup: cleanup tag, seed run id, spot id, and config id.
- Cleanup modes: `delete_seeded`, `archive_seeded`, and `noop`.
- Advice quality gate flags for seeded cleanup.
- PowerShell wrapper flags for seeded cleanup.
- CI workflow-dispatch seeded smoke deletes its own seeded fixture records.
- Tests for cleanup disabled, delete, noop, repeat cleanup, non-seeded refusal, and cleanup failure reporting.

Still not supported:

- Authenticated/admin-only debug seed and cleanup endpoints.
- Automatic cleanup scheduling for stale local seed records.
- Cleanup of related spot/config rows when they are orphaned.
- Running seeded live smoke on every pull request by default.

## Phase 105 Implemented Scope

Phase 105 adds token protection for seeded advice debug tooling.

Supported now:

- Shared debug access check for advice fixture seed and cleanup endpoints.
- Optional `DEBUG_ADVICE_FIXTURE_TOKEN` environment variable.
- Required `X-Debug-Token` header when the token is configured.
- Advice quality gate `--debug-token` support.
- PowerShell wrapper `-DebugToken` support.
- Reports show only whether a debug token is configured, never the secret value.
- CI seeded live smoke exercises the token-protected seed and cleanup path.
- Tests for missing/wrong/valid tokens and report masking.

Still not supported:

- User/account-based authentication for debug endpoints.
- Production-grade secret management integration.
- Per-action audit table for seed/cleanup calls.
- Running seeded live smoke on every pull request by default.

## Phase 106 Implemented Scope

Phase 106 adds audit logging for debug advice fixture operations.

Supported now:

- `advice_fixture_audit_events` table.
- Audit events for seed outcomes: `seeded`, `already_exists`, and `overwrite_rejected`.
- Audit events for cleanup outcomes: `deleted`, `archived`, `noop`, `skipped`, and `not_found`.
- Protected `GET /debug/advice-fixture-audit` endpoint with filters for case id, seed run id, action, success, and limit.
- Advice quality gate `--fetch-debug-audit` support.
- PowerShell wrapper `-FetchDebugAudit` support.
- CI seeded live smoke fetches audit events.
- Reports include audit event count, compact summaries, and warnings without exposing debug tokens.

Still not supported:

- User/account-linked audit identity.
- Long-term audit retention policy.
- Audit export/download endpoint.
- Running seeded live smoke on every pull request by default.

## Phase 107 Implemented Scope

Phase 107 adds compact diagnostics for seeded advice audit data.

Supported now:

- Protected `GET /debug/advice-fixture-audit/summary` endpoint.
- Audit summary fields: action counts, status counts, success/failure counts, case ids, seed run ids, latest event timestamp, and events.
- Advice quality gate fetches summary first and falls back to raw audit events.
- Markdown advice gate reports include an `Audit Summary` section.
- Documentation for manual summary lookup.
- Tests for summary auth, aggregation, filtering, report output, and fallback behavior.

Still not supported:

- Browser admin UI for audit diagnostics.
- User/account-linked audit identity.
- Long-term audit retention policy.
- Audit export/download endpoint.

## Phase 108 Implemented Scope

Phase 108 adds opt-in local history for advice quality gate runs.

Supported now:

- Compact history JSON format for advice quality gate summaries.
- `--append-history`, `--compare-history`, `--history-json`, and `--history-limit` in the Python gate.
- `-AppendHistory`, `-CompareHistory`, `-HistoryJson`, and `-HistoryLimit` in the PowerShell wrapper.
- History comparison deltas in JSON and Markdown reports.
- Safe history entries that omit debug tokens, full stdout, and full audit event payloads.
- Tests for history entry safety, append/limit behavior, comparison deltas, no-history behavior, and Markdown output.

Still not supported:

- Persistent CI history artifact download/upload.
- Browser dashboard for historical advice quality trends.
- Long-term retention policy beyond local `history_limit`.
- Automatic alerts on quality regression deltas.

## Phase 109 Implemented Scope

Phase 109 adds an optional regression guard on top of advice gate history.

Supported now:

- `--history-guard` policy evaluation.
- `--history-guard-mode warn|fail`.
- Limits for fixture failure delta, API failure delta, fixture skipped delta, audit failure count, and cleanup failure count.
- Forbidden audit statuses via repeated `--forbid-audit-status`.
- Guard violations in JSON and Markdown reports.
- Fail mode can turn an otherwise passing gate into `FAIL`.
- PowerShell wrapper support for history guard flags.
- Compact guard result in history entries.
- Tests for policy defaults, delta violations, absolute violations, warn/fail behavior, and Markdown output.

Still not supported:

- Persisted CI history guard using downloaded prior artifacts.
- Per-branch guard baselines.
- Automatic threshold tuning from recent history.
- Notification hooks for guard warnings.

## Phase 110 Implemented Scope

Phase 110 adds manual CI persistence for advice quality gate history.

Supported now:

- `workflow_dispatch` inputs for `use_history` and `history_guard_mode`.
- Best-effort previous history download through `scripts/ci_advice_history.py`.
- Seeded live smoke can append and compare history in CI.
- CI history guard can run in `warn` or `fail` mode for manual runs.
- Updated history upload as the `advice-quality-history` artifact.
- Helper summary command for CI logs.
- Tests for helper skip/list/summarize behavior.

Still not supported:

- Persistent history on pull request runs.
- Per-branch guard baselines.
- Automatic artifact selection beyond recent successful workflow runs.
- Notification hooks for guard warnings.

## Phase 111 Implemented Scope

Phase 111 defines the first narrow, machine-checkable MVP product scope.

Supported now:

- MVP scope id: `mvp_btn_bb_srp_flop_30_40bb_v1`.
- Scope checker for BTN vs BB SRP flop 30/40bb chipEV spots.
- API endpoint `POST /mvp/check-situation`.
- API endpoint `GET /mvp/readiness`.
- MVP quality rules requiring exact library, real solver, validated, EV-backed answers.
- Documentation in `docs/mvp-scope.md` and `docs/mvp-readiness-checklist.md`.

Still not supported:

- Treating all poker situations as covered by the MVP.
- Full GTO Wizard-scale precomputed database.
- Exact preflop, turn, river, multiway, ICM, PKO, bubble, ITM, and final-table advice.
- Treating similar-library or mock fallback responses as exact GTO.

## Phase 112 Implemented Scope

Phase 112 adds a coverage builder for the first MVP.

Supported now:

- MVP target coverage cells for stack bucket, board texture, hero bucket, and action line.
- API endpoint `GET /mvp/coverage`.
- API endpoint `POST /mvp/coverage/generate-missing-preview`.
- API endpoint `POST /mvp/coverage/create-missing-pack`.
- Missing-cell prioritization.
- Missing-pack generation through the existing spot-pack generator and `flop_probe_check_to_ip` template.
- Documentation in `docs/mvp-coverage.md`.

Still not supported:

- Generating multiple stack buckets inside one spot pack.
- Automatically running the solver after missing-pack creation.
- Solver-quality weighting by exploitability or EV-loss sensitivity.
- Full product coverage beyond the first MVP branch.

## Phase 113 Implemented Scope

Phase 113 adds a batch solve orchestrator for missing MVP coverage.

Supported now:

- API endpoint `POST /mvp/coverage/create-missing-batch`.
- Dry-run planning without database writes.
- Normal mode that creates a missing coverage spot pack and batch solve job.
- Response counters for generated, new, existing, queued, and skipped spots.
- Documentation in `docs/mvp-batch-solve.md`.

Still not supported:

- Automatic solver worker launch from the MVP endpoint.
- Batch progress streaming.
- Automatic activation of a completed MVP build.
- Exact-ready advice before solver completion and validation.

## Phase 114 Implemented Scope

Phase 114 adds a safe MVP batch runner shortcut.

Supported now:

- API endpoint `GET /mvp/batch/{batch_id}/status`.
- API endpoint `POST /mvp/batch/{batch_id}/run-chunk`.
- MVP batch ownership validation before status/run operations.
- Chunked solving with `max_items` capped at 25.
- Coverage before/after summaries for chunk runs.
- Documentation in `docs/mvp-solve-runner.md`.

Still not supported:

- Automatic continuous solver worker launch from MVP endpoints.
- Progress streaming.
- Automatic primary knowledge-base activation after solve completion.
- Exact-ready coverage from non-validated or non-EV-backed solver output.

## Phase 115 Implemented Scope

Phase 115 adds the first MVP readiness gate.

Supported now:

- API endpoint `GET /mvp/gate`.
- Gate checks for coverage, exact-ready data, primary build, real-solver sources, MVP batch backlog, source safety, and scope clarity.
- Readiness score from 0 to 100.
- Machine-readable status: `ready`, `warning`, or `blocked`.
- User-facing next actions for the current bottleneck.
- Documentation in `docs/mvp-readiness-gate.md`.

Still not supported:

- Automatic release certification.
- Automatic primary build activation.
- Exploitability-weighted gate scoring.
- User/account-specific production readiness gates.

## Phase 116 Implemented Scope

Phase 116 adds the first MVP Dashboard UI.

Supported now:

- Frontend route `/kb/mvp-dashboard`.
- Gate, readiness, and coverage panels.
- Top missing cells table.
- Missing batch dry-run/create controls.
- MVP batch status and chunk-run controls.
- Frontend API client and TypeScript types for the MVP endpoints.

Still not supported:

- Charts beyond compact progress bars and tables.
- WebSocket updates while a solver chunk runs.
- Automatic config selection.
- Production release dashboard with auth and role-based permissions.

## Phase 117 Implemented Scope

Phase 117 adds automatic MVP solver config recommendation.

Supported now:

- API endpoint `GET /mvp/recommended-config`.
- Solver config priority: `texas_solver`, then other real solvers, then demo/fake configs.
- Machine-readable flags for real/demo/no-config states.
- MVP Dashboard auto-fills the missing batch `config_id` when a recommended config exists.
- Dashboard warning when only demo/fake configs are available.
- Documentation in `docs/phase-117-mvp-config-selector.md`.

Still not supported:

- Automatic real TexasSolver config creation.
- Binary health validation inside the config selector.
- One-click end-to-end MVP solve orchestration.

## Phase 118 Implemented Scope

Phase 118 adds the first one-click MVP solve flow.

Supported now:

- API endpoint `POST /mvp/solve-next`.
- Combined missing-batch planning, batch creation, first chunk run, and coverage before/after summary.
- Dry-run preview that does not write a batch or run solver work.
- MVP Dashboard quick-fill panel with preview and create-and-run actions.
- Created one-click batch is pushed into the manual runner controls automatically.
- Documentation in `docs/phase-118-one-click-mvp-solve.md`.

Still not supported:

- Continuous background MVP solving from one click.
- Live WebSocket progress while chunks run.
- Automatic primary knowledge-base activation after solving.
- Treating demo/fake configs as real GTO-like sources.

## Phase 119 Implemented Scope

Phase 119 adds a bounded MVP chunk orchestrator.

Supported now:

- API endpoint `POST /mvp/batch/{batch_id}/run-until-limit`.
- Dry-run planning for repeated MVP chunk execution.
- Safe limits for `max_chunks`, `max_items_per_chunk`, and total requested work.
- Per-iteration result history.
- Coverage before/after summary for the whole series.
- MVP Dashboard controls for planning and running a chunk series.
- Documentation in `docs/phase-119-mvp-chunk-orchestrator.md`.

Still not supported:

- True background solving worker.
- WebSocket/live progress updates.
- Automatic primary build activation after a successful series.
- Production-grade scheduling, cancellation, and worker pool management.

## Phase 120 Implemented Scope

Phase 120 adds durable MVP run jobs.

Supported now:

- Database-backed `MvpRunJob` records.
- API endpoints to create, list, read, execute, and cancel MVP run jobs.
- Run jobs store bounded chunk-series parameters.
- Executed jobs persist parsed run results for later dashboard reads.
- MVP Dashboard panel for recent run jobs.
- Documentation in `docs/phase-120-mvp-run-jobs.md`.

Still not supported:

- True asynchronous/background worker pickup.
- Live progress streaming while a run job executes.
- Retrying failed run jobs as a new durable retry job.
- Automatic primary build activation after run completion.

## Phase 121 Implemented Scope

Phase 121 adds the first MVP run worker entrypoint.

Supported now:

- Reusable MVP run job execution service in `app.core.mvp_run_jobs`.
- API run-job execution uses the shared service path.
- CLI worker `scripts/run_mvp_run_worker.py`.
- Worker executes queued jobs oldest-first with `--max-jobs`.
- Optional `--json` summary output.
- Dashboard shows a worker command when queued run jobs exist.
- Documentation in `docs/phase-121-mvp-run-worker.md`.

Still not supported:

- Long-running daemon mode by default.
- Distributed worker locks and heartbeats.
- Live worker status in the dashboard.
- Automatic retry policy for failed run jobs.

## Phase 122 Implemented Scope

Phase 122 adds MVP worker daemon status and loop mode.

Supported now:

- Database-backed `MvpWorkerStatus` records.
- Worker loop mode in `scripts/run_mvp_run_worker.py`.
- Worker heartbeat/status updates.
- API endpoints `GET /mvp/workers` and `GET /mvp/workers/{worker_id}`.
- Stale heartbeat detection in worker responses.
- MVP Dashboard worker status and daemon command guidance.
- Documentation in `docs/phase-122-mvp-worker-daemon.md`.

Still not supported:

- Distributed worker locks.
- Heartbeat-based recovery for interrupted running jobs.
- Live progress streaming from active worker jobs.
- Safe cancellation of already-running jobs.

## Phase 123 Implemented Scope

Phase 123 adds claim leases for MVP run jobs.

Supported now:

- Claim metadata on `MvpRunJob`: owner, timestamps, expiry, attempts.
- Claim/release/renew/clear repository helpers.
- Worker execution claims jobs before running.
- API execution claims jobs as `api-execute`.
- Expired queued claims can be released and claimed again.
- Run job responses expose claim metadata and expired status.
- Dashboard shows claim owner and attempt count.
- Documentation in `docs/phase-123-mvp-worker-claims.md`.

Still not supported:

- Postgres `SKIP LOCKED`-style distributed locking.
- Automatic recovery of already-running crashed jobs.
- Worker heartbeat renewal during very long single solve chunks.
- Admin UI for manually releasing claims.

## Phase 124 Implemented Scope

Phase 124 adds stuck MVP run job recovery.

Supported now:

- Recovery service for stuck `queued` and `running` MVP run jobs.
- Dry-run recovery preview.
- API endpoint `POST /mvp/run-jobs/recover-stuck`.
- CLI recovery mode in `scripts/run_mvp_run_worker.py`.
- Worker startup recovery before claiming queued jobs.
- MVP Dashboard controls for previewing and applying recovery.
- Documentation in `docs/phase-124-mvp-stuck-job-recovery.md`.

Still not supported:

- Postgres `SKIP LOCKED`-style distributed locking.
- Heartbeat renewal inside long-running external solver calls.
- Dedicated operator page for per-job manual overrides.
- Alerting/notification when stuck jobs are detected.

## Phase 125 Implemented Scope

Phase 125 adds active heartbeat renewal during MVP run execution.

Supported now:

- Active run jobs renew `heartbeat_at` and `claim_expires_at` around each MVP chunk.
- Renewal checks that the current worker still owns the claim.
- Worker status heartbeat is refreshed during active run execution.
- Worker summaries include `heartbeat_renewal_count`.
- CLI worker output includes heartbeat renewal count.
- MVP Dashboard shows last run-job heartbeat in the claim column.
- Documentation in `docs/phase-125-mvp-worker-heartbeat-renewal.md`.

Still not supported:

- Heartbeat emitted from inside one blocking external solver process.
- Postgres `SKIP LOCKED`-style distributed row locking.
- Live websocket progress streaming.
- Dedicated active-job pause/force-release admin controls.

## Phase 126 Implemented Scope

Phase 126 adds safe cancellation for queued and running MVP run jobs.

Supported now:

- Cancel request metadata on `MvpRunJob`.
- API cancel endpoint can request cancellation for running jobs.
- Queued jobs cancel immediately.
- Running jobs stop cooperatively after the current safe chunk checkpoint.
- Cancelled running jobs save partial result JSON and clear claim metadata.
- Worker summaries include `cancelled_count`.
- MVP Dashboard can cancel running jobs and shows cancel-request state.
- Documentation in `docs/phase-126-mvp-safe-running-cancel.md`.

Still not supported:

- Force-killing one blocking external solver process mid-call.
- Pause/resume of active run jobs.
- Live websocket progress streaming.
- Dedicated active-job operator console.

## Phase 127 Implemented Scope

Phase 127 adds worker progress snapshots for MVP run jobs.

Supported now:

- Progress metadata on `MvpRunJob`.
- Durable latest progress snapshot JSON.
- Worker saves progress at run start, before chunks, after chunks, and final stop.
- Run job read/list responses include parsed progress.
- API endpoint `GET /mvp/run-jobs/{run_id}/progress`.
- Worker JSON summary includes latest progress snapshots for processed jobs.
- MVP Dashboard shows chunk progress and last progress time.
- Documentation in `docs/phase-127-mvp-worker-progress.md`.

Still not supported:

- Push-based websocket progress updates.
- Progress emitted from inside one blocking external solver call.
- Historical progress timeline.
- Per-combo solver progress within a single chunk.

## Phase 128 Implemented Scope

Phase 128 adds an event log for MVP run jobs and workers.

Supported now:

- Append-only `mvp_run_events` table.
- Lifecycle events for created, claimed, started, progress, done, failed, cancel requested, cancelled, and recovered.
- API endpoint `GET /mvp/run-jobs/{run_id}/events`.
- API endpoint `GET /mvp/run-events`.
- Recent event type filtering.
- Parsed event metadata in API responses.
- MVP Dashboard shows recent MVP run events.
- Documentation in `docs/phase-128-mvp-worker-event-log.md`.

Still not supported:

- Event retention/compaction policy.
- Dedicated operator timeline page.
- Websocket event streaming.
- Cross-worker trace ids beyond run/worker ids.

## Phase 129 Implemented Scope

Phase 129 adds an operator timeline UI for MVP run events.

Supported now:

- Dashboard can select a run job and load its event timeline.
- Timeline button in the MVP run jobs table.
- Event type filters for common lifecycle events.
- Timeline rows show type, run id, worker id, timestamp, message, and metadata JSON.
- Fallback to recent global MVP run events when no run is selected.
- Selected run highlighting.
- Documentation in `docs/phase-129-mvp-operator-timeline-ui.md`.

Still not supported:

- Dedicated full-page operator console.
- Websocket/live event streaming.
- Server-side pagination in the timeline panel.
- Event retention controls.

## Phase 130 Implemented Scope

Phase 130 adds live auto-refresh to the MVP operator dashboard.

Supported now:

- Lightweight polling for run jobs, worker statuses, recent events, and selected timeline.
- Live refresh toggle.
- Interval controls for 5s, 10s, and 30s.
- Active/idle polling behavior.
- Last-updated and refreshing indicators.
- Overlapping request guard.
- Manual refresh uses the lightweight worker-surface refresh path.
- Documentation in `docs/phase-130-mvp-live-auto-refresh.md`.

Still not supported:

- Websocket/live server push.
- Browser notifications for failures.
- User-persisted refresh preferences.
- Server-side pagination in the timeline UI.

## Phase 131 Implemented Scope

Phase 131 adds worker/run-job alerts to the MVP operator dashboard.

Supported now:

- Backend alert builder for stale workers, failed run jobs, expired queued claims, stale running jobs, pending cancellation, and recovery candidates.
- API endpoint `GET /mvp/workers/alerts`.
- Severity counts for critical, warning, and info alerts.
- Stable alert ids and operator action hints.
- MVP Dashboard alert panel with refresh, recovery preview, and timeline actions.
- Live refresh updates alerts together with jobs, workers, and events.
- Documentation in `docs/phase-131-mvp-worker-alerts.md`.

Still not supported:

- Browser notifications.
- Alert acknowledgement/snooze.
- Persistent alert history table.
- Websocket alert push.

## Phase 132 Implemented Scope

Phase 132 adds acknowledgement and snooze state for MVP worker alerts.

Supported now:

- Persistent `mvp_worker_alert_states` table.
- Alert states: open, acknowledged, snoozed, resolved.
- Backend action endpoints for acknowledge, snooze, unsnooze, and resolve.
- Dynamic worker alerts are merged with stored operator state.
- Snoozed alerts are hidden by default and can be shown with `include_snoozed=true`.
- Resolved alerts are hidden by default.
- MVP Dashboard supports acknowledge, snooze 15m, snooze 1h, unsnooze, resolve, and show snoozed.
- Documentation in `docs/phase-132-mvp-alert-acknowledgement.md`.

Still not supported:

- Alert history/audit event stream.
- Browser notifications.
- Per-user alert preferences.
- Alert assignment to an operator.
- Websocket alert push.

## Phase 133 Implemented Scope

Phase 133 adds an audit log for MVP worker alert actions.

Supported now:

- Persistent `mvp_worker_alert_events` table.
- Audit events for acknowledged, snoozed, unsnoozed, and resolved actions.
- Events store actor, note, previous status, next status, snooze expiry, metadata, and timestamp.
- Alert action repository functions write state and audit events together.
- API endpoint `GET /mvp/workers/alerts/{alert_id}/events`.
- API endpoint `GET /mvp/workers/alert-events`.
- Global event filters for alert id, event type, actor, and limit.
- MVP Dashboard shows recent alert actions and per-alert history.
- Documentation in `docs/phase-133-mvp-alert-audit-log.md`.

Still not supported:

- Dedicated full-page operator audit console.
- Alert event retention controls.
- Alert assignment to a named operator.
- Browser notifications.
- Websocket alert event push.

## Phase 134 Implemented Scope

Phase 134 adds ownership/assignment to MVP worker alerts.

Supported now:

- Assignment fields on `mvp_worker_alert_states`.
- Alert audit events for assigned and unassigned actions.
- API endpoints for assign and unassign.
- Alert list filters for assigned owner and unassigned alerts.
- MVP Dashboard supports Assign to me, Unassign, and All/Unassigned/Mine filters.
- Documentation in `docs/phase-134-mvp-alert-assignment.md`.

Still not supported:

- Real user accounts.
- Role-based alert ownership.
- Assignment notification routing outside the dashboard.

## Phase 135 Implemented Scope

Phase 135 adds the first notification queue for MVP worker alerts.

Supported now:

- Persistent `mvp_alert_notifications` table.
- Notification policy for critical alerts, assigned alerts, failed run jobs, and stale workers.
- Dedupe keys by alert id, notification type, and recipient.
- API endpoints to list notifications, build notifications, mark sent, and mark skipped.
- MVP Dashboard notification panel.
- Documentation in `docs/phase-135-mvp-alert-notifications.md`.

Still not supported:

- Telegram/email/Slack delivery.
- Background notification scheduler.
- Browser push notifications.
- Per-user notification preferences.
- Notification retry worker.

## Phase 136 Implemented Scope

Phase 136 adds an automatable scheduler for MVP alert notifications.

Supported now:

- Persistent `mvp_notification_scheduler_state` table.
- Scheduler service for one-shot and looped notification builds.
- API endpoints for scheduler status, run-once, and cooperative stop.
- CLI script `scripts/run_mvp_notification_scheduler.py`.
- MVP Dashboard shows scheduler health and can run/stop the scheduler.
- Documentation in `docs/phase-136-mvp-notification-scheduler.md`.

Still not supported:

- In-process FastAPI background scheduler.
- OS service installation.
- Telegram/email/Slack delivery.
- Browser push notifications.
- Notification retry worker.

## Phase 137 Implemented Scope

Phase 137 adds delivery channels for MVP alert notifications.

Supported now:

- Delivery service for queued notifications.
- Dashboard delivery channel.
- Log delivery channel.
- Unsupported channel handling through skipped notifications.
- API endpoints for bulk delivery and single notification delivery.
- CLI script `scripts/run_mvp_notification_delivery.py`.
- MVP Dashboard supports Deliver queued and per-notification Deliver.
- Documentation in `docs/phase-137-mvp-notification-delivery.md`.

Still not supported:

- Telegram/Slack/email delivery.
- Browser push notifications.
- Delivery retry worker.
- Delivery rate limiting.

## Phase 138 Implemented Scope

Phase 138 adds retry and dead-letter metadata for MVP alert notifications.

Supported now:

- Retry metadata on notification rows: attempts, max attempts, next retry, last attempt, dead-letter timestamp.
- Failed delivery backoff.
- Retryable notification selection.
- Retry service for reset-to-queued plus delivery.
- API endpoints for retryable notifications and retry-failed.
- CLI script `scripts/run_mvp_notification_retry.py`.
- MVP Dashboard shows retry metadata and can run Retry failed.
- Documentation in `docs/phase-138-mvp-notification-retry.md`.

Still not supported:

- Automatic retry worker service.
- Per-channel retry policies.
- Manual dead-letter replay from dashboard.
- External delivery channels such as Telegram, Slack, and email.

## Phase 139 Implemented Scope

Phase 139 adds configurable notification channel policy.

Supported now:

- Persistent `mvp_notification_channel_configs` table.
- Channel/recipient config for enabled state, minimum severity, max per run, max attempts, backoff schedule, dry-run, and metadata.
- API endpoints to list, read, and update channel configs.
- Delivery respects enabled/min severity/dry-run/max-per-run settings.
- Retry failure handling uses config max attempts and backoff schedule.
- MVP Dashboard includes compact dashboard-channel config controls.
- Documentation in `docs/phase-139-mvp-notification-channel-config.md`.

Still not supported:

- Full notification settings admin page.
- Auth-backed recipients.
- Telegram/Slack/email/browser delivery.
- Per-channel rate-limit windows.

## Phase 140 Implemented Scope

Phase 140 adds Telegram as the first external MVP alert notification channel.

Supported now:

- `telegram` channel support in notification build, scheduler, delivery, and retry schemas.
- Safe Telegram channel defaults: disabled, dry-run, critical-only, low max-per-run.
- Telegram Bot API delivery through `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- Environment guard through `TELEGRAM_ENABLED`.
- HTML-safe Telegram message formatting.
- CLI scripts accept `--channel telegram`.
- MVP Dashboard can switch channel config/actions between dashboard, log, and telegram.
- Documentation in `docs/phase-140-mvp-telegram-notifications.md`.

Still not supported:

- Per-user Telegram identity mapping.
- Telegram inline action buttons.
- Slack/email/browser push channels.
- Notification settings admin page.
- Hosted dashboard deep links in notification messages.

## Phase 141 Implemented Scope

Phase 141 adds interactive Telegram action buttons for MVP alert notifications.

Supported now:

- Telegram inline keyboard on alert notifications.
- Callback payload parser and builder for acknowledge, assign, snooze, and resolve actions.
- Telegram webhook endpoint at `/integrations/telegram/webhook`.
- Optional webhook secret validation through `TELEGRAM_WEBHOOK_SECRET`.
- Existing alert repository actions are reused, preserving alert audit events.
- Telegram callback confirmation through `answerCallbackQuery`.
- Optional Dashboard URL button through `MVP_DASHBOARD_URL`.
- CLI smoke helper `scripts/smoke_telegram_webhook.py`.
- Documentation in `docs/phase-141-mvp-telegram-action-buttons.md`.

Still not supported:

- Telegram user to app-user mapping.
- Role-based authorization for Telegram actions.
- Editing original Telegram messages after callbacks.
- Telegram slash commands.
- Automatic webhook registration.

## Phase 142 Implemented Scope

Phase 142 adds Telegram identity and permission checks for alert action buttons.

Supported now:

- Env-based Telegram operator policy through `TELEGRAM_ALLOWED_USER_IDS` and `TELEGRAM_ADMIN_USER_IDS`.
- Deny-by-default behavior when no policy is configured.
- Development bypass through `TELEGRAM_ALLOW_ALL_ACTIONS=true`.
- Allowed users can acknowledge, assign, and snooze alerts.
- Admin users can also resolve alerts.
- Forbidden callbacks do not mutate alert state.
- Alert audit actors use stable `telegram:<id>` values.
- Telegram usernames are preserved in alert notes when available.
- CLI smoke helper `scripts/smoke_telegram_policy.py`.
- Documentation in `docs/phase-142-mvp-telegram-identity-permissions.md`.

Still not supported:

- Telegram users stored in the database.
- Telegram-to-app account linking.
- Permission management UI.
- Per-alert-type permissions.
- Dynamic policy reload without environment changes.

## Phase 143 Implemented Scope

Phase 143 updates Telegram alert messages after successful inline actions.

Supported now:

- Telegram `editMessageText` helper for callback messages.
- Action state message formatter with alert id, action, status, actor, role, timestamp, and result.
- Webhook response includes `message_updated` and `message_update_error`.
- Successful callbacks attempt to update the original Telegram message.
- Forbidden, missing, and unknown callbacks do not edit the message.
- Telegram edit failures do not break completed alert actions.
- Updated messages keep only a Dashboard button when `MVP_DASHBOARD_URL` is configured.
- CLI preview helper `scripts/smoke_telegram_message_update.py`.
- Documentation in `docs/phase-143-mvp-telegram-message-updates.md`.

Still not supported:

- Smart per-action Telegram keyboards.
- Storing Telegram message references in the database.
- Updating Telegram messages outside callback handling.
- Full current alert snapshot rendering.
- Localized Telegram templates.

## Phase 144 Implemented Scope

Phase 144 stores Telegram message references for MVP alert cards.

Supported now:

- Persistent `mvp_telegram_message_refs` table.
- Repository helpers for upsert, list, get, mark update success, and mark update failure.
- Telegram delivery stores refs from `sendMessage` responses.
- Telegram callback handling restores refs from callback message metadata.
- Stored refs can be updated through `editMessageText` helper.
- Diagnostic API at `/integrations/telegram/message-refs`.
- CLI helper `scripts/list_telegram_message_refs.py`.
- Documentation in `docs/phase-144-mvp-telegram-message-refs.md`.

Still not supported:

- Automatic Telegram refresh after dashboard-side alert actions.
- UI panel for Telegram refs.
- Cleanup/retention policy.
- Multi-chat sync orchestration.
- Persisting full Telegram API response payloads.

## Phase 145 Implemented Scope

Phase 145 adds the main JSON decision entrypoint for GTO Wizard-like answers.

Supported now:

- External table-state JSON adapter to internal `PokerSituation`.
- Endpoint `POST /decision/from-json`.
- CLI helper `scripts/answer_from_json.py`.
- Required field validation with `invalid` response instead of unsafe advice.
- Opponent stacks, hero stack, active player status, current bets, pot, blinds, action history, and tournament context are preserved.
- Derived stack pressure metadata: effective stack, hero stack in BB, covered seats, seats covering hero, active opponent stacks.
- Response categorizes actions into best, plus-EV, mixed, minus-EV, and bad groups.
- Example JSON files in `examples/decision_json/`.
- Documentation in `docs/phase-145-json-decision-api.md`.

Still not supported:

- Full ICM solver answers.
- Guaranteed exact answer for every JSON spot before the knowledge base is populated.
- Advanced multiway solving.
- UI/UX flow for uploading JSON files.

## Phase 146 Implemented Scope

Phase 146 adds the first reproducible knowledge-base seed pack.

Supported now:

- Seed config `config/kb_seed/btn_vs_bb_flop_seed.json`.
- Seed generator for BTN vs BB flop SRP spots.
- CLI helper `scripts/seed_kb_mvp.py`.
- Modes: preview, save, solve, all.
- Idempotent solve mode that skips existing done solutions unless `--overwrite` is used.
- Demo solver solutions are stored in the normal solution library with seed metadata.
- `/decision/from-json` can return `ready / library` for seeded exact spots.
- Seed inventory endpoint `/knowledge-base/seed/inventory`.
- Documentation in `docs/phase-146-kb-seed-pack.md`.

Still not supported:

- Real GTO quality by default.
- Broad coverage across positions, streets, and tournament stages.
- ICM seed packs.
- Automatic demo-to-real solution replacement.

## Phase 147 Implemented Scope

Phase 147 connects seed packs to the normal knowledge-base build pipeline.

Supported now:

- Seed build mode through `scripts/seed_kb_mvp.py --mode build`.
- Seed run-build mode through `scripts/seed_kb_mvp.py --mode run-build --run-items N`.
- Seed builds create normal spot packs, batch solve jobs, and knowledge-base build rows.
- Endpoint `POST /knowledge-base/seed/build`.
- Seed inventory reports seed build counts alongside direct seed solution counts.
- Documentation in `docs/kb-fill-pipelines.md`.

Still not supported:

- Automatic activation of seed builds.
- Real solver quality guarantees without a configured real solver runtime.
- Full seed metadata injection into every batch-solved solution record.

## Phase 148 Implemented Scope

Phase 148 makes seed builds real-solver configurable.

Supported now:

- CLI `--solver-kind` override for seed build and run-build.
- CLI `--config-id` override for using an existing solver config version.
- CLI `--solver-version` override for explicit solver provenance.
- API support for `config_id`, `solver_kind`, and `solver_version` in `POST /knowledge-base/seed/build`.
- Seed inventory separates direct seed real/demo counts and build real/demo counts.
- Tests for solver-kind and config-id seed build paths.
- Documentation in `docs/phase-148-real-solver-seed-build.md`.

Still not supported:

- Bundling or auto-installing a real TexasSolver binary.
- Guaranteeing real solver execution when runtime env falls back to fake solver.
- Automatic chunk continuation based on quality gates.

## Phase 149 Implemented Scope

Phase 149 adds a runtime gate for real solver seed runs.

Supported now:

- Runtime status helper in the solver registry.
- Endpoint `GET /solver/runtime-status`.
- CLI helper `scripts/check_real_solver_runtime.py`.
- Seed CLI `--strict-real` flag.
- Seed API `strict_real` flag.
- Strict real run-build blocks before batch solve when the runtime would use fake fallback.
- Strict real post-run quality assertion for `validated` and `texas_solver_action_evs`.
- Tests for runtime fallback status, strict-real blocking, endpoint blocking, and non-strict build creation.
- Documentation in `docs/phase-149-real-solver-runtime-gate.md`.

Still not supported:

- Automatic TexasSolver installation.
- Automatic repair when strict real quality check fails.
- Long-running strict-real scheduler with pause/resume quality gates.

## Phase 150 Implemented Scope

Phase 150 verifies the first Docker-backed real TexasSolver seed solve.

Supported now:

- Existing exported TexasSolver runtime under `vendor_bin/texas_solver`.
- Docker image `pokerbot-texas-solver-builder:latest` verified.
- Runtime status reaches `ready` with an absolute Docker runner command.
- Strict-real seed run completed one real solver item.
- Stored solution is `validated` and `texas_solver_action_evs`.
- Added exact JSON smoke file `examples/decision_json/btn_vs_bb_flop_real_seed_20bb.json`.
- `/decision/from-json` returns `ready/library` with `is_real_solver=true` for the 20bb seed spot.
- CLI seed runner supports `--retry-failed` for rerunning fixed failed items.
- Documentation in `docs/phase-150-texas-solver-runtime-setup.md`.

Still not supported:

- Automatic startup of Docker Desktop without operator privileges.
- Broad real seed fill beyond the first verified spot.
- Persistent `.env` loading by the Python app process.

## Phase 151 Implemented Scope

Phase 151 starts controlled real seed-base filling.

Supported now:

- Seed CLI inventory mode through `scripts/seed_kb_mvp.py --mode inventory`.
- Per-build seed inventory metadata: build, pack, batch, config, solver kind, queued/done/failed/skipped counts, validated count, EV-backed count, real/demo count, and failed samples.
- Full BTN vs BB flop seed build created for 80 planned TexasSolver spots.
- First strict-real chunk solved 3 real spots.
- Real build inventory reports 3 validated, EV-backed, real TexasSolver solutions and 0 failures.
- `/decision/from-json` smoke still returns `ready/library` with `is_real_solver=true` for the 20bb seed spot.
- Documentation in `docs/phase-151-controlled-real-seed-fill.md`.
- Mass seed config `config/kb_seed/btn_vs_bb_flop_mass_1000.json` for 1000 generated BTN vs BB flop spots.
- Long fill helper `scripts/run_mass_seed_fill.ps1` for strict-real chunked solving with inventory logging.
- Persistent Postgres runtime database via `docker-compose.yml` and `.env.local`.
- SQLite-to-Postgres migration helper `scripts/migrate_sqlite_to_postgres.py`.
- Test database isolation so pytest uses `test_pokerbot.db` and cannot drop the working database.
- Current mass fill migrated to Postgres with 37 validated, EV-backed, real TexasSolver solutions and 0 failures.
- Mass fill control report through `scripts/kb_mass_fill_status.py`.
- Mass fill worker now runs a strict database guard before long solving.
- Phase 153 prepared additional deterministic BTN vs BB seed configs: next 1000 and deep-stack 1000.
- Seed board generation supports `board_selection_offset` for reproducible adjacent board pages.
- Phase 154 ranks decision actions by EV first and normalizes answer categories into best, plus-EV, mixed, minus-EV, and bad groups.
- Phase 155 adds a mass-fill plan runner and status plan so multiple seed configs can be filled in a repeatable order.
- Phase 156 adds quality warnings for done solutions that are not validated, EV-backed, or real-solver marked.
- Phase 157 adds a quality repair tool for updating saved solution metadata without re-solving the spot.
- Phase 158 reports usable solution coverage separately from perfectly validated coverage.
- Phase 159 lets strict real fills continue through real EV-backed warning rows while still failing non-real or failed-quality rows.
- Phase 160 adds a KB-to-JSON smoke check proving solved rows can answer `/decision/from-json` style requests.
- Phase 161 improves answer copy when the best available action still has negative EV.
- Phase 162 makes seed inventory resilient when coverage JSON no longer contains seed-specific metadata.
- Phase 163 makes top-level JSON summaries honest when the best action is still negative EV.
- Phase 164 expands Russian decision explanations with plus-EV, mixed, minus-EV, and avoid groups.
- Phase 165 adds compact decision JSON output for practical CLI/API consumption.
- Phase 166 exposes compact JSON advice through `POST /decision/from-json/compact`.
- Phase 167 adds a batch JSON answer CLI for processing many table-state files.
- Phase 168 adds exact-only batch coverage checks so similar/fallback answers do not hide database gaps.
- Phase 169 adds a one-command runtime health report for Postgres, solution counts, and mass-fill state.
- Phase 170 lets mass-fill workers pass the DB guard and retry transient failed solver items.
- Phase 171 makes mass-fill workers wait for Docker engine readiness before invoking TexasSolver.
- Phase 172 skips empty chunks after a config is complete so the fill plan advances immediately.
- Phase 173 adds a one-command Docker/Postgres preflight launcher for long KB fill sessions.
- Phase 174 adds a one-command launcher for the compact JSON decision API.
- Phase 175 adds a UTF-8 PowerShell client for sending JSON spots to the compact advice API.
- Phase 176 exports solved real-solver rows as ready-to-send external decision JSON examples.
- Phase 177 exposes knowledge-base runtime health through the API for operators and future UI.
- Phase 178 adds PID persistence and a one-command operator status report for long-running API and KB fill sessions.
- Phase 179 prevents duplicate real-solver fill plans while allowing restart after stale PID files.
- Phase 180 moves the sequential exact-solution fill queue into an extensible JSON manifest.
- Phase 181 adds offline remote-solver bundles for reserving, solving, and idempotently importing exact-solution work without exposing PostgreSQL.
- Phase 182 adds a direct Linux TexasSolver build, remote bundle runner, and Colab notebook for cloud-assisted KB growth.
- Phase 183 adds a secret-free Colab worker source packager that excludes local databases and runtime artifacts.
- Phase 184 adds immediate release of abandoned remote-bundle reservations back into the local queue.
- Phase 185 adds configurable long-lived offline leases so local workers do not reclaim active Colab bundle tasks too early.
- Phase 186 replaces N+1 health-report lookups with bulk SQL queries so operator status remains responsive while the KB grows.
- Phase 187 validates the first real Colab Linux solve: 25 TexasSolver EV-backed results, safe idempotent late import, and a new 50-task cloud bundle with a 24-hour lease.
- Phase 188 adds a remote bundle audit CLI for Colab result, reservation, and lease visibility.
- Phase 189 adds guarded Colab bundle preparation that blocks accidental overlapping reservations by default.
- Phase 190 includes remote Colab bundle visibility in the one-command operator status report.
- Phase 191 adds one-command idempotent Colab result ingestion with bundle-ID archival for durable audit history.
- Phase 192 adds two tournament-oriented BTN vs BB flop exact-solution packs, expanding the manifest target from 3000 to 5000 generated spots.
- Phase 193 increases operator KB-health tolerance for the expanded manifest while preserving one-command status visibility.
- Phase 194 adds a hidden continuation monitor so the expanded manifest starts automatically after the current legacy fill process exits.
- Phase 195 exposes the continuation-monitor PID and liveness in the unified operator status command.
- Phase 196 exports validated TexasSolver EV-backed PostgreSQL rows into a versioned JSONL dataset for future approximate-model training.
- Phase 197 audits exact-solver JSONL rows and writes deterministic train, validation, and test splits before approximate-model experiments.
- Phase 198 adds a transparent nearest-neighbor approximate baseline with holdout evaluation; exact TexasSolver lookup remains authoritative.
- Phase 199 adds a holdout quality gate that keeps the current approximate baseline offline because it does not meet API-fallback thresholds.
- Phase 200 upgrades the offline baseline to weighted 3-neighbor voting, improving holdout metrics while remaining below the unchanged API gate.
- Phase 201 adds a reproducible offline scikit-learn MLP classifier and EV regressor experiment on the audited holdout split.
- Phase 202 enriches offline KNN and MLP inputs with poker-aware made-hand, overcard, suit, and straight-window features.
- Phase 203 adds a strictly scoped offline-only MLP advisor; it is not connected to the main exact-library decision API.
- Phase 204 adds an exact-vs-approximate comparator for one JSON situation and for offline JSONL datasets. It reports action agreement and EV error while keeping TexasSolver records authoritative.
- Phase 205 adds an optional deterministic 75/10/10/5 train, validation, test, and reserved shadow split protocol for future unbiased approximate-model checks.
- Phase 206 trains a separate shadow-reserved offline MLP v2 artifact on exact TexasSolver rows and evaluates only the ordinary test split. The reserved shadow split remains unopened.
- Phase 207 writes reproducible approximate-model manifests with SHA-256 fingerprints, JSONL row counts, linked reports, and an explicit unopened-shadow marker.
- Phase 208 exposes MLP optimizer convergence in training summaries and records a converged shadow-reserved v3 experiment without opening the reserved shadow split.
- Phase 209 verifies the practical off-table JSON workflow, adds a concise runbook, and lets strict batch answer checks persist UTF-8 JSON reports with `--output`.
- Phase 210 adds a training-snapshot freshness report so operators can see when the growing PostgreSQL exact library should be exported again before offline retraining.
- Phase 211 includes training-snapshot freshness in the unified operator status command beside API, PostgreSQL, fill-worker, and Colab-bundle state.
- Phase 212 adds a sixth non-overlapping BTN vs BB flop exact-solution pack with balanced 8bb to 100bb stack coverage, expanding the persistent manifest target from 5000 to 6000 spots.
- Phase 213 makes exact seed generation branch-aware for flop OOP check and bet nodes while preserving the original TexasSolver tree root for branch traversal.
- Phase 214 defines the first adjacent exact branch pack for BTN decisions facing a BB flop donk bet of 33% pot. It remains separate from the check-to-BTN approximate-model scope.
- Phase 215 fixes branch-conditioned reach propagation in the local TexasSolver descendant-node EV exporter and renders CALL actions with the actual amount to call.
- Phase 216 adds an auditable PostgreSQL recovery tool that marks pre-fix descendant-node EV rows stale and returns their batch items to the persistent solve queue.
- Phase 217 marks the pre-fix ML training snapshot invalid so approximate-model experiments cannot be mistaken for current production candidates.
- Phase 218 resumes local and Colab exact-library growth from the rebuilt TexasSolver exporter while keeping older cloud inputs out of the import path.
- Phase 219 adds a mandatory remote exporter revision marker so Colab workers and PostgreSQL imports reject pre-fix solver artifacts.
- Phase 220 exposes incompatible pre-fix Colab artifacts in operator audits while retaining them as local history.
- Phase 221 clears an invalid training-snapshot marker only after a successful fresh exact-dataset export.
- Phase 222 adds positional TexasSolver traversal and seed generation for BB flop decisions facing a BTN 33% c-bet after checking.
- Phase 223 validates the first real BB-facing-cbet descendant solve and adds its 1000-spot pack to the persistent exact fill plan.
- Phase 224 removes seed regeneration and N+1 solution lookups from runtime-health inventory reporting.
- Phase 225 defines a 1000-spot BB-facing-BTN-cbet75 adjacent pack for real-solver validation.
- Phase 226 rejects materially mismatched solver action branches instead of silently treating the nearest size as an exact solution.
- Phase 227 archives the obsolete shallow c-bet75 smoke build and enables the validated 25bb-plus c-bet75 pack in the persistent fill manifest.
- Phase 228 defines a 1000-spot BTN-facing-BB-donk75 pack with stack depths that preserve the requested solver branch.
- Phase 229 validates the BTN-facing-donk75 exact branch and adds its 1000 spots to the persistent fill manifest.
- Phase 230 adds a manifest-gated post-fill pipeline for corrected JSONL export, shadow-preserving splits, offline MLP retraining, evaluation, and model manifests.
- Phase 231 adds a hidden monitor that automatically launches the offline AI refresh once every reviewed exact pack is complete.
- Phase 232 records the active 10000-spot fill handoff and the only revision-guarded Colab bundle that should be solved next.
- Phase 233 adds six-hour parallel Colab plans with non-overlapping revision-guarded lane reservations, batch ingest, and batch release automation.
- Phase 234 makes large cloud-bundle reservation efficient by refreshing batch counters once per exported lane.
- Phase 235 makes Colab notebook downloads lane-specific so parallel results can be imported without manual renaming.
- Phase 236 adds one-command status visibility for parallel Colab lane reservations and downloaded results.
- Phase 237 imports every downloaded revision-guarded Colab result in the remote inbox with one idempotent command.
- Phase 238 imports a completed parallel Colab plan and safely reserves its next non-overlapping cloud wave.
- Phase 239 blocks parallel cloud rollover when a lane result is partial, duplicated, or belongs to another bundle.
- Phase 240 adds a hidden idempotent inbox monitor that imports downloaded Colab result files from `remote_io`.
- Phase 241 expands the reviewed exact-fill manifest from 10,000 to 14,000 spots with four non-overlapping packs on already validated adjacent flop branches.
- Phase 242 adds compact seed-build CLI summaries so large persistent PostgreSQL queues do not flood operator terminals.
- Phase 243 records the active four-runtime cloud handoff and the queued 14,000-spot persistent PostgreSQL target.
- Phase 244 recovers partial Colab plans by importing completed lanes and releasing only lanes whose result files are missing.
- Phase 245 replaces fragile six-hour Colab retries with four conservative 81-task lanes targeting about 1.69 hours each.
- Phase 246 reports archived revision-compatible Colab performance and recommends conservative future lane sizes.
- Phase 247 reserves adaptive revision-guarded Colab plans sized from archived real solver measurements.
- Phase 248 includes archived Colab performance and adaptive lane sizing in the unified runtime status.
- Phase 249 imports a completed short cloud wave and reserves its next adaptively sized revision-guarded wave with one command.
- Phase 250 stages reserved parallel lanes into a Google Drive queue, generates one pinned Colab notebook per lane, and syncs returned result files into the existing revision-guarded local inbox.
- Phase 251 documents the supported Colab Enterprise path for fully unattended scheduled notebook execution after Google Cloud project, region, bucket, service account, and budget policy are selected.
- Phase 252 automatically reclaims expired Colab reservations through the existing inbox monitor so shutdowns, lost runtimes, and abandoned cloud lanes do not leave persistent exact-solver tasks stranded.
- Phase 253 releases two abandoned 81-task Colab lanes and prepares Drive-backed Round 03 with four fresh non-overlapping 81-task lanes for 324 additional exact solutions.

Still not supported:

- Automatic full seed scheduler.
- Automatic cleanup/archiving of older fake seed builds.
- Broad coverage beyond the current BTN vs BB flop MVP seed pack.
- ICM, bubble, ITM, final table, and multiway real fills.
- Browser automation for creating, logging into, and starting standard managed Colab sessions.
- Provisioned Colab Enterprise schedules and Cloud Storage resources.
