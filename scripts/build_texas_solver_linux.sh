#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_DIR="${ROOT}/third_party/solvers/TexasSolver-console"
BUILD_DIR="${SOURCE_DIR}/build"
INSTALL_DIR="${SOURCE_DIR}/install"
OUT_DIR="${ROOT}/vendor_bin/texas_solver_linux"

if [[ ! -f "${SOURCE_DIR}/CMakeLists.txt" ]]; then
  echo "TexasSolver-console source is missing: ${SOURCE_DIR}" >&2
  exit 1
fi

cmake -S "${SOURCE_DIR}" -B "${BUILD_DIR}" -DCMAKE_BUILD_TYPE=Release
cmake --build "${BUILD_DIR}" --target install --parallel "${TEXAS_SOLVER_BUILD_JOBS:-$(nproc)}"

mkdir -p "${OUT_DIR}"
cp -a "${INSTALL_DIR}/." "${OUT_DIR}/"
chmod +x "${OUT_DIR}/console_solver"

echo "TexasSolver Linux package exported to ${OUT_DIR}"
echo "Binary: ${OUT_DIR}/console_solver"
echo "Resources: ${OUT_DIR}/resources"
