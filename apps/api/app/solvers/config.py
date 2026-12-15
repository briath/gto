from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.models.schemas import SolverStatus


@dataclass(frozen=True)
class SolverConfig:
    real_solver_enabled: bool
    solver_kind: str
    command: Optional[str]
    workdir: Optional[str]
    resource_dir: Optional[str]
    input_mode: str
    output_filename: str
    run_root: str
    timeout_seconds: int


def get_solver_config() -> SolverConfig:
    return SolverConfig(
        real_solver_enabled=os.getenv("REAL_SOLVER_ENABLED", "false").lower() in {"1", "true", "yes", "on"},
        solver_kind=os.getenv("REAL_SOLVER_KIND", "fake").lower(),
        command=os.getenv("REAL_SOLVER_COMMAND") or None,
        workdir=os.getenv("REAL_SOLVER_WORKDIR") or None,
        resource_dir=os.getenv("REAL_SOLVER_RESOURCE_DIR") or None,
        input_mode=os.getenv("REAL_SOLVER_INPUT_MODE", "cli_args").lower(),
        output_filename=os.getenv("REAL_SOLVER_OUTPUT_FILE", "result.json"),
        run_root=os.getenv("SOLVER_RUNS_DIR", "solver_runs"),
        timeout_seconds=int(os.getenv("REAL_SOLVER_TIMEOUT_SECONDS", "120")),
    )


def command_configured(config: SolverConfig) -> bool:
    return bool(config.command and config.command.strip())


def binary_found(config: SolverConfig) -> bool:
    if not command_configured(config):
        return False
    executable = shlex.split(config.command, posix=False)[0].strip('"')
    if os.path.isabs(executable) or os.path.exists(executable):
        return os.path.exists(executable)
    return shutil.which(executable) is not None


def resolve_resource_dir(config: SolverConfig) -> Optional[str]:
    if config.resource_dir:
        return config.resource_dir
    if config.workdir:
        candidate = Path(config.workdir) / "resources"
        if candidate.exists():
            return str(candidate)
    return None


def solver_version(config: SolverConfig) -> Optional[str]:
    if not binary_found(config):
        return None
    try:
        process = subprocess.run(
            shlex.split(config.command, posix=False) + ["--version"],
            cwd=config.workdir or None,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception:
        return None
    text = (process.stdout or process.stderr).strip()
    return text[:200] or None


def build_solver_status(selected_adapter: str, fallback: str = "fake_external_solver") -> SolverStatus:
    config = get_solver_config()
    return SolverStatus(
        real_solver_enabled=config.real_solver_enabled,
        solver_kind=config.solver_kind,
        selected_adapter=selected_adapter,
        command_configured=command_configured(config),
        binary_found=binary_found(config),
        version=solver_version(config),
        fallback=fallback,
        workdir=config.workdir,
        resource_dir=resolve_resource_dir(config),
        input_mode=config.input_mode,
        output_filename=config.output_filename,
        run_root=config.run_root,
    )
