from __future__ import annotations

from typing import Dict, Optional

from app.solvers.config import binary_found, command_configured, get_solver_config
from app.solvers.external_solver import ExternalSolverAdapter
from app.solvers.texas_solver import TexasSolverAdapter


def get_solver_adapter():
    config = get_solver_config()
    if config.real_solver_enabled and config.solver_kind == "texas_solver" and binary_found(config):
        return TexasSolverAdapter(timeout_seconds=config.timeout_seconds)
    return ExternalSolverAdapter(timeout_seconds=config.timeout_seconds)


def get_solver_runtime_status() -> Dict[str, object]:
    config = get_solver_config()
    command_ok = command_configured(config)
    binary_ok = binary_found(config)
    will_use_real = bool(config.real_solver_enabled and config.solver_kind == "texas_solver" and binary_ok)
    fallback_reason: Optional[str] = None
    if not will_use_real:
        if not config.real_solver_enabled:
            fallback_reason = "REAL_SOLVER_ENABLED is false."
        elif config.solver_kind != "texas_solver":
            fallback_reason = f"REAL_SOLVER_KIND is {config.solver_kind}, not texas_solver."
        elif not command_ok:
            fallback_reason = "REAL_SOLVER_COMMAND is missing."
        elif not binary_ok:
            fallback_reason = "REAL_SOLVER_COMMAND binary was not found."
        else:
            fallback_reason = "Real solver runtime is not ready."
    selected_adapter = "TexasSolverAdapter" if will_use_real else "ExternalSolverAdapter"
    return {
        "status": "ready" if will_use_real else "not_ready",
        "real_solver_enabled": config.real_solver_enabled,
        "solver_kind": config.solver_kind,
        "real_solver_command": config.command,
        "command_configured": command_ok,
        "binary_found": binary_ok,
        "selected_adapter": selected_adapter,
        "will_use_real_solver": will_use_real,
        "fallback_reason": fallback_reason,
        "timeout_seconds": config.timeout_seconds,
        "workdir": config.workdir,
        "resource_dir": config.resource_dir,
        "input_mode": config.input_mode,
        "output_filename": config.output_filename,
        "run_root": config.run_root,
    }
