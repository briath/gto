# How To Grow The Solution Base

This file describes how to keep filling the app with ready solver answers.

## What "Growing The Base" Means

The app does not train a neural model here. It generates poker spots, solves them, stores `solution_records`, and then Real Answer can use them.

Each stored spot is hero-hand specific: board, action line, stack/pot context, position family, and hero cards must resolve to the same `spot_id` for Real Answer to return an exact library answer.

## Recommended First Run

Use the UI:

1. Open `Knowledge Base`.
2. Select scope `BTN vs BB SRP flop 30bb`.
3. Select a solver config.
4. Click `Создать KB build`.
5. Run with `max_items = 5`.
6. Check coverage and quality.
7. Increase `max_items` gradually.

## API Flow

1. List scopes:

```http
GET /knowledge-base/scopes
```

2. Create build:

```http
POST /knowledge-base/builds
```

```json
{
  "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
  "config_id": "fake_external_solver_...",
  "name": "BTN vs BB flop KB run 001"
}
```

3. Run build in small chunks:

```http
POST /knowledge-base/builds/{build_id}/run
```

```json
{
  "max_items": 10,
  "retry_failed": false,
  "stop_on_error": false
}
```

4. Repeat run until `solved_percent` is high enough.

## Script Flow

Create a build against an existing config:

```powershell
.\scripts\create_kb_build.ps1 -ScopeId kb_btn_bb_srp_flop_30bb_v1 -ConfigId <config_id>
```

Create a demo build with a default fake config:

```powershell
.\scripts\create_kb_build.ps1 -UseDefaultConfig -SolverKind fake_external_solver
```

Run the build in controlled chunks:

```powershell
.\scripts\run_kb_build.ps1 -BuildId <build_id> -MaxItems 5
```

For real solver smoke testing, start with one item:

```powershell
.\scripts\run_kb_build.ps1 -BuildId <build_id> -MaxItems 1 -StopOnError
```

## Seed Build Flow

For reproducible JSON-answer seed spots, use build-based seed mode:

```powershell
python scripts/seed_kb_mvp.py --mode preview --limit 10
python scripts/seed_kb_mvp.py --mode build
python scripts/seed_kb_mvp.py --mode run-build --run-items 5
```

For a real-solver smoke, pass an explicit real config or solver kind:

```powershell
python scripts/seed_kb_mvp.py --mode build --solver-kind texas_solver --limit 1
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1
python scripts/seed_kb_mvp.py --mode run-build --config-id <real_config_id> --run-items 1
```

Use `--solver-kind texas_solver` only when the real solver environment is configured. If the real solver binary is unavailable, the runtime can still fall back to demo output.

Before writing real solver seed results, check runtime and use strict mode:

```powershell
python scripts/check_real_solver_runtime.py
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real
```

Strict mode blocks the run if the app would use fake fallback instead of `TexasSolverAdapter`.

Phase 150 verified the Docker-backed TexasSolver path. Use absolute runner paths:

```powershell
$runner = (Resolve-Path 'scripts\run_texas_solver_docker.ps1').Path
$resources = (Resolve-Path 'vendor_bin\texas_solver\resources').Path
$env:REAL_SOLVER_COMMAND = "powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR = $resources
```

If a previous item failed because runtime config was wrong, rerun with:

```powershell
python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --limit 1 --run-items 1 --strict-real --retry-failed
```

Phase 36 verified this flow with TexasSolver build `kb_fab686baf11f4a1c`, but that build was generated before range-aware hero filtering and should not be used as an EV-quality source.

Phase 37 fixed range-aware generation and created `kb_e24364c48ba9437d`.

Phase 38 completed `kb_e24364c48ba9437d`:

- `24/24` solved;
- `0` failed;
- `validated: 24`;
- `texas_solver_action_evs: 24`.

Use this build as the first real EV-backed starter library.

Phase 39 adds inventory checks:

```http
GET /knowledge-base/inventory
```

Current local inventory:

- active: `kb_e24364c48ba9437d`;
- archived diagnostic: `kb_fab686baf11f4a1c`;
- archived demo: `kb_ce32c7a8737141a5`;
- total solutions: `52`;
- real solutions: `28`;
- demo solutions: `24`;
- validated EV-backed solutions: `24`.

Before expanding the base, confirm that the target build is `active` or at least `candidate`. Do not use `demo` or `diagnostic` builds as the primary Real Answer source.

Phase 40 adds safe archive/restore controls:

```http
POST /knowledge-base/builds/{build_id}/archive
POST /knowledge-base/builds/{build_id}/restore
```

Archived builds stay in the database, but archived-only solutions are ignored by Real Answer. Use `docs/kb-maintenance.md` as the maintenance checklist before starting a larger solve run.

Phase 41 adds a controlled expansion path:

```http
POST /knowledge-base/expansion-preview
GET /knowledge-base/builds/{build_id}/readiness
```

Current healthy expansion candidate:

- `kb_8bc973f2432b4239`;
- planned: `54`;
- existing active skipped: `24`;
- new real solved: `30`;
- remaining queued: `0`;
- validated: `54`;
- EV-backed: `54`;
- readiness: `ready_for_activation`.

Phase 42 completed this candidate. Phase 43 then activated it explicitly.

Phase 43 activated the expansion build:

- current primary: `kb_8bc973f2432b4239`;
- previous primary: `kb_e24364c48ba9437d`;
- Real Answer now prefers solutions that belong to the explicit primary build;
- the old starter build is not archived and can be reactivated if needed.

Phase 45 adds the expansion gate:

- run `GET /knowledge-base/primary-audit` before creating a new expansion build;
- if audit is `broken`, expansion scopes are blocked;
- use `POST /knowledge-base/primary/rollback` to return to the previous primary;
- inspect `GET /knowledge-base/events?limit=20` to see activation, audit, rollback, and blocked-expansion events.

Phase 46 adds the next-expansion planner:

```http
GET /knowledge-base/coverage-gaps
GET /knowledge-base/next-expansions
```

Use the highest-priority recommendation as the next candidate, preview it, then create the build from the UI. Current supported roadmap branches include BTN vs BB 20bb/40bb flop scopes, a flop c-bet response scope, and small turn/river subsets.

Phase 47 starts the first controlled 40bb expansion:

- build: `kb_8d27eeea8b004a30`;
- scope: `kb_btn_bb_srp_flop_40bb_v1`;
- planned: `48`;
- smoke solved: `3`;
- failed after retry: `0`;
- readiness: `continue`.

Continue this build in small chunks before activating anything.

Phase 48 completed the 40bb candidate:

- build: `kb_8d27eeea8b004a30`;
- solved: `48/48`;
- failed: `0`;
- validated: `48`;
- EV-backed: `48`;
- readiness: `ready_for_activation`;
- still not primary.

Next step is compare/audit before deciding whether to activate it.

Phase 49 reviewed the 40bb candidate:

- activation decision: `keep_as_active_branch`;
- normal primary activation is blocked without `force_cross_branch_activation=true`;
- current primary remains `kb_8bc973f2432b4239`;
- 40bb branch remains usable for exact 40bb Real Answer matches.

Phase 50 adds branch-aware Real Answer:

- `GET /knowledge-base/branches` shows ready coverage branches;
- Real Answer returns `branch_key`, `branch_build_id`, and `branch_usage_status`;
- 30bb primary and 40bb active branch are visible as separate coverage branches.

Phase 51 adds branch match preview:

- call `POST /knowledge-base/branch-match-preview` with the same payload as Real Answer;
- use `exact_match` to show a confident answer path;
- use `similar_branch_available` only with a warning;
- use `queued_or_unsolved` to queue this exact spot;
- use `missing_branch` to plan the next spot-pack/branch expansion.

Phase 52 adds route decisions:

- call `POST /knowledge-base/spot-route-decision` when the UI needs a direct next step;
- use `use_exact_answer` and `use_active_branch_answer` to fetch Real Answer;
- use `queue_exact_solve` to enqueue a missing exact spot;
- use `create_branch_candidate` to plan the next branch scope;
- inspect `candidate_branch` to decide what coverage to generate next.

Phase 53 adds one-click route actions:

- call `POST /knowledge-base/spot-route-action` after a route is selected;
- use `get_real_answer` to fetch exact primary/active branch answers;
- use `queue_exact_solve` to create a solve job;
- use `use_similar_with_warning` only when the route allows a similar answer;
- use `create_branch_candidate` to get a draft for future coverage expansion.

Phase 54 adds branch candidate backlog:

- `create_branch_candidate` now saves a candidate row;
- call `GET /knowledge-base/branch-candidates` to inspect missing branch backlog;
- repeated candidate creation deduplicates by position/street/stack/action line;
- use `PATCH /knowledge-base/branch-candidates/{candidate_id}` to adjust status, priority, or promotion metadata.

Phase 55 adds promotion preview:

- call `POST /knowledge-base/branch-candidates/{candidate_id}/promotion-preview`;
- pass the target `config_id`;
- inspect `can_promote`, generated spot count, and warnings before creating a real build;
- use unsupported/rejected warnings to clean backlog candidates before solving.

Phase 56 adds real candidate promotion:

- call `POST /knowledge-base/branch-candidates/{candidate_id}/promote`;
- use `auto_run=false` for normal planning;
- use `auto_run=true` and small `max_items` for a controlled smoke run;
- promoted builds use scope id `candidate:{candidate_id}`;
- repeated promotion is idempotent and returns the existing build.

Phase 57 adds candidate build workflow:

- call `GET /knowledge-base/branch-candidates/{candidate_id}/build-status`;
- run `POST /knowledge-base/branch-candidates/{candidate_id}/build-run` with `smoke`, `chunk`, or `full`;
- use `GET /knowledge-base/branch-candidates/{candidate_id}/activation-decision` when readiness looks good;
- follow `next_action` instead of guessing the next solve step.

Phase 58 adds failure recovery:

- call `GET /knowledge-base/branch-candidates/{candidate_id}/failures` when workflow says `inspect_failures`;
- use `POST /knowledge-base/branch-candidates/{candidate_id}/retry-failed`;
- set `run_after_retry=true` to retry and immediately run a small chunk;
- inspect repeated failures before continuing large runs.

Phase 59 adds promotion parameter editing:

- pass generation overrides to promotion preview and promote;
- reduce `max_boards` and `hands_per_board` for small smoke branches;
- keep preview and promote override payloads identical;
- empty required lists are rejected by validation.

Phase 60 adds promotion presets:

- call `GET /knowledge-base/branch-candidate-promotion-presets` to list available presets;
- use `preset_id=smoke` for the first viability check;
- use `preset_id=small` for an early controlled branch;
- use `preset_id=standard` for the normal default branch;
- use `preset_id=broad` only after smoke/small runs look healthy;
- pass explicit fields such as `max_boards` together with `preset_id` when you want to override one preset value.

Phase 61 adds preset recommendations:

- call `GET /knowledge-base/branch-candidates/{candidate_id}/promotion-preset-recommendation?config_id=...`;
- inspect `recommended_preset_id` before previewing or promoting;
- inspect `estimated_spots_by_preset` to understand solver cost;
- use `Apply recommended` in the UI to fill the promotion editor;
- treat blocked presets as a safety signal, especially `broad`.

Phase 62 adds saved promotion plans:

- call `POST /knowledge-base/branch-candidates/{candidate_id}/promotion-plan` after choosing a preset;
- save `preset_id`, tuned overrides, and notes before spending solver time;
- preview/promote without explicit overrides will use the saved plan;
- explicit preview/promote fields still override the saved plan;
- use notes to explain when the branch should be solved.

Phase 63 adds the candidate plan queue:

- call `POST /knowledge-base/branch-candidate-plan-queue`;
- pass the solver `config_id` used for preview validation;
- inspect `ready`, `blocked`, `needs_plan`, and `already_promoted` counts;
- promote `ready` candidates;
- run build workflow for `already_promoted` candidates;
- create or fix saved plans for `needs_plan` and `blocked` candidates.

Phase 64 adds safe bulk actions:

- call `POST /knowledge-base/branch-candidate-plan-queue/bulk-action`;
- start with `preview_ready` to inspect what will be touched;
- use `promote_ready` with a small limit to create candidate KB builds;
- reload the queue with promoted candidates;
- use `run_promoted_smoke` before larger chunks;
- inspect per-candidate result messages and warnings after every bulk action.

Phase 65 adds queue audit before bulk actions:

- call `POST /knowledge-base/branch-candidate-plan-queue/audit`;
- choose the intended action before auditing;
- require `can_run_bulk=true` before bulk actions in normal operator workflow;
- review duplicate branch shape warnings;
- fix blocked candidates before promote or smoke runs;
- use the recorded KB event as an audit trail.

Phase 66 enforces audit tokens for dangerous bulk actions:

- run audit for the exact intended action;
- use the returned `audit_token` for `promote_ready` or `run_promoted_smoke`;
- remember that tokens expire after 15 minutes;
- tokens are one-time use;
- if the queue changes after audit, run audit again;
- `preview_ready` stays available without token.

Phase 67 stores audit approvals in the database:

- audit tokens now persist in `knowledge_base_candidate_audit_approvals`;
- tokens still expire and remain one-time use;
- token validation reads DB approval state;
- used approvals keep `used_at` for traceability;
- approval rows can be inspected later when building an audit-history UI.

Phase 68 adds approval history:

- call `GET /knowledge-base/branch-candidate-plan-queue/audit-approvals`;
- use `active_only=true` to see currently usable approvals;
- filter by `intended_action` when debugging a specific bulk workflow;
- inspect `is_active`, `is_used`, and `is_expired`;
- use history to explain why a token no longer works.

Phase 69 adds approval detail tracing:

- call `GET /knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}`;
- inspect related audit and bulk events;
- inspect affected candidate ids and build ids;
- use messages to reconstruct what happened during bulk action;
- use detail view when investigating why a token was consumed.

Phase 70 adds approval detail diffing:

- audit approvals now store a queue snapshot;
- approval detail returns `queue_changed`, `current_queue_fingerprint`, and `queue_diff`;
- use diff rows to see whether candidates were added, removed, updated, promoted, or changed readiness;
- for old approvals without snapshots, use the limited candidate-presence diff as a backward-compatible hint;
- if `queue_changed=true`, run a fresh audit before any dangerous bulk action.

Phase 71 adds a full approval detail page:

- open `/kb/audit-approvals/{token}` from approval history;
- read the usability verdict before using a token;
- use the Queue Diff filters to focus on changed candidates;
- use Event Timeline to trace audit and bulk events;
- use the page as the operator investigation view when a bulk token is rejected.

Phase 72 adds deep links for investigations:

- open `/kb/branch-candidates/{candidate_id}` from approval detail or queue diff;
- open `/kb/builds/{build_id}` from approval detail, queue diff, event timeline, or candidate detail;
- use candidate detail to load build status, failures, and activation decision;
- use build detail to check coverage/readiness and continue smoke/chunk runs;
- follow candidate/build links instead of copying IDs manually.

Phase 73 adds breadcrumbs and return context:

- links from approval detail carry `fromApproval`;
- links from candidate detail to build carry `fromCandidate`;
- candidate/build pages show breadcrumbs for the current investigation path;
- use breadcrumbs to return to approval or candidate context without manually finding the token/id again.

Phase 74 makes candidate detail editable:

- open `/kb/branch-candidates/{candidate_id}` from approval diff;
- edit candidate status, priority, and reason directly on the detail page;
- save or repair the promotion plan without returning to Analyzer;
- validate overrides JSON before saving or previewing;
- run promotion preview with a selected solver config;
- promote candidate and follow the build link into `/kb/builds/{build_id}`.

Phase 75 adds action confirmations:

- candidate promote now requires reviewing safety checks and typing `PROMOTE`;
- candidate build runs require reviewing checks and typing `RUN`;
- build detail runs require reviewing checks and typing `RUN`;
- blocked checks disable confirmation until the issue is fixed;
- use readiness/preview before confirming expensive or state-changing actions.

Phase 76 records manual confirmation events:

- detail pages write a KB event before promote/run actions execute;
- if event recording fails, the action is stopped;
- events store modal checks, confirmation text, mode, max items, and approval/candidate context;
- approval detail timelines can show manual actions linked through `from_approval`;
- use these events to reconstruct manual operator actions after a queue diff.

Phase 77 adds actor attribution:

- set the operator label on candidate/build detail pages;
- manual confirmation events store the label as `actor`;
- empty labels become `unknown_operator`;
- approval detail timeline shows who confirmed manual actions;
- remember this is an operator label, not authenticated identity yet.

## Suggested Parameters

For local testing:

```json
{
  "max_items": 5
}
```

For real solver smoke:

```json
{
  "max_items": 1,
  "stop_on_error": true
}
```

For overnight solving:

```json
{
  "max_items": 50,
  "retry_failed": true,
  "stop_on_error": false
}
```

## Expanding Coverage

Grow in this order:

1. More boards in the same BTN vs BB flop scope.
2. More hero buckets.
3. More stack depths: 20bb, 40bb, 60bb.
4. Turn scopes.
5. River scopes.
6. More position families.

## Quality Rules

- Do not treat fake solver output as real GTO.
- For real use, configure a real solver binary first.
- Prefer real solver configs over fake/demo configs for production Real Answer.
- For range-profile packs, hero hands must be inside the selected IP range profile.
- Watch failed counts and `quality_status_distribution`.
- Watch `solver_source_distribution`: real data and demo data should not be confused.
- Prefer continuing only when new chunks show `quality_status=validated` and `ev_source=texas_solver_action_evs`.
- Use `/knowledge-base/inventory` after every KB run to confirm the build status and active source.
- Use `/knowledge-base/branch-match-preview` before manual Real Answer to understand whether the spot is exact, similar, missing, or unsupported.
- Use `/knowledge-base/spot-route-decision` when the UI should guide the user to the next action automatically.
- Use `/knowledge-base/spot-route-action` when the UI should execute the route action instead of only explaining it.
- Use `/knowledge-base/branch-candidates` to plan future coverage from missing route decisions.
- Use candidate promotion preview before spending solver time on a new branch.
- Promote only after preview looks useful; promoted candidates still need normal solve/readiness/activation checks.
- After promotion, use candidate build workflow to run smoke, chunks, readiness, and activation decision from one place.
- If a candidate build fails, inspect failures and retry before activation decisions.
- Use promotion overrides to keep new candidate builds small and controlled.
- Prefer promotion presets over hand-entering the same promotion parameters every time.
- Prefer the recommendation endpoint when you are unsure which preset to use.
- Save candidate promotion plans when a branch should be solved later.
- Use the candidate plan queue as the operator checklist for planned KB growth.
- Use bulk actions only after previewing the ready queue and keep limits small.
- Run candidate plan queue audit before bulk promote or smoke actions.
- Treat audit tokens as short-lived approval for one dangerous bulk action.
- Persistent audit approvals are now the source of truth for bulk token validation.
- Use audit approval history when reviewing or debugging bulk operations.
- Inspect approval detail when tracing audit to bulk action.
- Inspect approval detail diff before reusing an approval after any queue or plan change.
- Open the full approval detail page for stale, used, expired, or rejected bulk approvals.
- Use candidate/build deep links from approval detail to investigate changed queue rows.
- Keep `fromApproval`/`fromCandidate` query context when sharing investigation links.
- Fix candidate metadata or promotion plan directly from candidate detail before promoting.
- Treat manual promote/run confirmations as the detail-page equivalent of bulk audit safety.
- Treat manual action events as the audit trail for detail-page state changes.
- Use operator labels consistently so manual events can be traced to the right person/session.
- Use `/decision/recommend` as the product-facing check after every new build: exact answers should return `source=library`, real solver provenance, a useful best action, and high/medium confidence.
- Use `/decision/recent` to see which missing or queued advisor spots should be prioritized for the next branch candidate or KB build.
- Use `/decision/parse-situation` to test common text descriptions before asking for a recommendation; parser draft events reveal which fields users often omit.
- Use `/decision/inbox` as the future OCR/overlay gateway: external tools should send text or structured spots there, then the UI can open valid items in Advisor.
- Use `scripts/capture_to_inbox.py` to test the local screen-capture bridge with manual OCR text before wiring real OCR.
- Use capture OCR artifacts to debug recognition quality before trusting any OCR-derived Advisor spot.
- Use region profiles in `config/capture.local.json` and run `python scripts\capture_to_inbox.py --config config\capture.local.json --regions --ocr --no-send` to calibrate table zones before sending realtime spots.
- Use `python scripts/seed_kb_mvp.py --mode inventory` after every seed run; continue only when real seed builds show validated, EV-backed, real solutions and zero failures.
- Fill the real BTN vs BB flop seed base in strict chunks: `python scripts/seed_kb_mvp.py --mode run-build --solver-kind texas_solver --run-items 5 --strict-real --retry-failed`.
- Use `config/kb_seed/btn_vs_bb_flop_mass_1000.json` for the first large generated seed pack: 50 flop boards x 4 hero hands x 5 stack depths = 1000 queued solutions.
- Then use `config/kb_seed/btn_vs_bb_flop_mass_next_1000.json` and `config/kb_seed/btn_vs_bb_flop_mass_deep_1000.json` as the next two controlled BTN vs BB expansion packs.
- Use `scripts/run_mass_seed_fill.ps1` for long controlled fills; it runs strict-real chunks, logs to `reports/mass_seed_fill.log`, and records inventory after every chunk.
- Keep the runtime on Postgres before long fills. See `docs/postgres-persistent-db.md`; do not run mass fills against `sqlite:///./pokerbot.db`.
- Keep scope changes small and documented.
- Use `queue_if_similar=true` in Real Answer when showing a similar answer while exact solving is queued.
