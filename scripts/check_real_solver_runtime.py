from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.solvers.registry import get_solver_runtime_status


def main() -> int:
    status = get_solver_runtime_status()
    print(json.dumps(status, indent=2, ensure_ascii=False))
    return 0 if status["will_use_real_solver"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
