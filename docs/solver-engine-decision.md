# Solver Engine Decision

Phase 5 cloned and inspected two candidates under `third_party/solvers`:

- `TexasSolver`: `third_party/solvers/TexasSolver`
- `postflop-solver`: `third_party/solvers/postflop-solver`

## TexasSolver

Observed locally:

- License: GNU AGPL v3.
- README says it supports Windows, macOS, Linux.
- README says it supports cross-language calls.
- README says it can dump strategy to JSON.
- Source contains `src/api.cpp`, exposing an `api(input_file, resource_dir, mode)` function.
- Source contains `src/tools/CommandLineTool.cpp`, with text commands:
  - `set_pot`
  - `set_effective_stack`
  - `set_board`
  - `set_range_ip`
  - `set_range_oop`
  - `set_bet_sizes`
  - `build_tree`
  - `start_solve`
  - `dump_result`

Pros:

- Best fit for our current external-process adapter.
- Has command-style input and JSON strategy dump.
- Standalone engine direction is clear.

Cons:

- AGPL/commercial licensing must be handled carefully for hosted/commercial use.
- Current cloned branch is GUI-oriented; console build/release binary may need extra setup.
- Parser still needs real JSON output samples from a built solver.

## postflop-solver

Observed locally:

- License: AGPL-3.0-or-later.
- Rust library, not primarily a CLI.
- README says open-source development has been suspended since October 2023.
- Exposes `PostFlopGame`, `ActionTree`, `Range`, `solve`, and exploitability utilities.
- Examples exist under `examples/`.

Pros:

- Strong fit for a future Rust-native postflop service.
- Clean solver concepts and documented library API.
- Good for a dedicated worker/service later.

Cons:

- Less direct fit for our current subprocess JSON adapter.
- Requires building a wrapper binary/service around the Rust library.
- Open-source development is suspended.

## Decision

Use **TexasSolverAdapter skeleton** as the first real solver integration path because it aligns better with the existing external-process pipeline.

Keep **postflop-solver** cloned as a second candidate for a future Rust worker/service adapter.

## Phase 5 Implementation Strategy

Phase 5 does not require building the real solver binary yet. It adds:

- solver config and status discovery;
- adapter registry;
- TexasSolver adapter skeleton;
- TexasSolver command translator;
- TexasSolver output parser fixture;
- UI visibility into fake vs real solver status.

Phase 6 should build or download a real TexasSolver console binary and run one tiny BTN vs BB flop spot end-to-end.

