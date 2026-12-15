#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <bundle.json> <result.json>" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BINARY="${ROOT}/vendor_bin/texas_solver_linux/console_solver"
RESOURCES="${ROOT}/vendor_bin/texas_solver_linux/resources"

if [[ ! -x "${BINARY}" ]]; then
  echo "TexasSolver Linux binary is missing. Run scripts/build_texas_solver_linux.sh first." >&2
  exit 1
fi

export REAL_SOLVER_ENABLED=true
export REAL_SOLVER_KIND=texas_solver
export REAL_SOLVER_COMMAND="${BINARY}"
export REAL_SOLVER_RESOURCE_DIR="${RESOURCES}"
export REAL_SOLVER_INPUT_MODE=cli_args
export REAL_SOLVER_TIMEOUT_SECONDS="${REAL_SOLVER_TIMEOUT_SECONDS:-300}"
export REMOTE_SOLVER_WORKERS="${REMOTE_SOLVER_WORKERS:-1}"

python "${ROOT}/scripts/solve_remote_solver_bundle.py" --input "$1" --output "$2" --workers "${REMOTE_SOLVER_WORKERS}"
