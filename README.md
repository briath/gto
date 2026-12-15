# PokerBOT

PokerBOT is being rebuilt as an off-table poker study and decision analysis app.

## Phase 1 API

Run from the repository root:

```powershell
python -m uvicorn app.main:app --app-dir apps/api
```

Health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Run tests:

```powershell
python -m pytest
```

## Current Operator Commands

Start the persistent PostgreSQL-backed real-solver fill plan:

```powershell
.\scripts\start_kb_mass_fill.ps1
```

Start the JSON decision API:

```powershell
.\scripts\start_decision_api.ps1
```

Inspect the API, database, fill process, and recent fill log:

```powershell
.\scripts\status_pokerbot.ps1
```

Send an exported solved JSON situation to the compact advice API:

```powershell
.\scripts\ask_decision.ps1 -Path examples\decision_json\ready_kb\bb_vs_btn_flop_4c3c2c_ad2d_20bb_bet_e1d517b6.json
```

Create a secret-free Linux worker archive for the Colab notebook:

```powershell
python scripts/create_colab_worker_package.py
```

Import and archive a downloaded Colab result:

```powershell
python scripts/ingest_colab_result.py
```

Run an exact-only offline batch check and save the answers:

```powershell
python scripts/answer_json_batch.py examples/decision_json/ready_kb --exact-only --fail-on-missing --output reports/ready_kb_batch_answers.json
```

See `docs/offline-json-analysis-runbook.md` for the current off-table JSON workflow and MVP boundaries.

The existing `DREAM` folder is kept as reference research code.

## Phase 2 Web Analyzer

Start the API in one terminal:

```powershell
python -m uvicorn app.main:app --app-dir apps/api
```

Start the web app in another terminal:

```powershell
cd apps/web
npm install
npm run dev
```

The frontend reads `VITE_API_BASE_URL`; copy `apps/web/.env.example` to `apps/web/.env.local` if you need a custom API URL.

## Phase 3 Cache And Jobs

The analyzer now stores decision analyses in SQLite. The first identical `Analyze` request returns `source: mock`; the next identical request returns `source: cache`.

Default database:

```text
pokerbot.db
```

Useful endpoints:

```text
POST /analyze-decision
POST /solve-jobs
GET  /solve-jobs
GET  /solve-jobs/{job_id}
```

The `Queue solve` button creates a queued mock solver job. A real solver worker is planned for the next phase.

## Phase 4 Solver MVP

The app now has a solver-shaped execution path:

```text
POST /solver/capability
POST /solve-jobs/{job_id}/run
```

The current solver is a fake external process used to validate the integration pipeline. It supports only heads-up flop chipEV spots. See:

```text
docs/solver-scope.md
docs/phase-4-solver-adapter-mvp.md
```

## Phase 5-7 TexasSolver Path

Candidate solvers were cloned into:

```text
third_party/solvers/TexasSolver
third_party/solvers/TexasSolver-console
third_party/solvers/postflop-solver
```

TexasSolver is selected as the first real adapter target. postflop-solver is kept as a future Rust-service candidate.

Real solver configuration:

```powershell
$env:REAL_SOLVER_ENABLED="true"
$env:REAL_SOLVER_KIND="texas_solver"
$env:REAL_SOLVER_COMMAND="C:\path\to\TexasSolverConsole.exe"
$env:REAL_SOLVER_WORKDIR="C:\path\to\TexasSolver"
$env:REAL_SOLVER_RESOURCE_DIR="C:\path\to\TexasSolver\resources"
$env:REAL_SOLVER_INPUT_MODE="cli_args"
$env:REAL_SOLVER_OUTPUT_FILE="result.json"
$env:SOLVER_RUNS_DIR="solver_runs"
$env:REAL_SOLVER_TIMEOUT_SECONDS="120"
```

Status endpoint:

```text
GET /solver/status
```

Smoke command:

```powershell
$env:PYTHONPATH="apps/api"
python -m app.solvers.smoke_texas_solver
```

Phase 6 wires the TexasSolver adapter to a real console-style process. If no binary is configured, the app keeps using the fake external solver.

Phase 7 adds a Docker build for the TexasSolver `console` branch:

```powershell
.\scripts\build_texas_solver.ps1
```

On Windows, use the Docker wrapper command printed by the build script:

```powershell
$runner=(Resolve-Path "scripts/run_texas_solver_docker.ps1").Path
$resources=(Resolve-Path "vendor_bin/texas_solver/resources").Path
$env:REAL_SOLVER_COMMAND="powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR=$resources
```
