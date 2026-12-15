from __future__ import annotations

import subprocess
import time
from typing import Any, Callable, Dict


def wait_for_docker_runtime(
    *,
    wait_seconds: int = 30,
    interval_seconds: float = 2.0,
    runner: Callable[..., Any] = subprocess.run,
    sleeper: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    attempts = 0
    last_error = ""
    deadline = time.monotonic() + max(0, wait_seconds)
    while True:
        attempts += 1
        try:
            completed = runner(
                ["docker", "info", "--format", "{{.ServerVersion}}"],
                check=False,
                capture_output=True,
                text=True,
            )
            if completed.returncode == 0:
                return {
                    "ready": True,
                    "attempts": attempts,
                    "server_version": completed.stdout.strip(),
                    "error": "",
                }
            last_error = (completed.stderr or completed.stdout or "docker info failed").strip()
        except OSError as exc:
            last_error = str(exc)
        if time.monotonic() >= deadline:
            return {"ready": False, "attempts": attempts, "server_version": "", "error": last_error}
        sleeper(interval_seconds)
