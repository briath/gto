#!/usr/bin/env bash
set -euo pipefail

mkdir -p /out
cp -a /src/TexasSolver-console/install/. /out/
chmod +x /out/console_solver || true

cat <<'TEXT'
TexasSolver console package exported to /out.

Expected files:
  /out/console_solver
  /out/resources
TEXT
