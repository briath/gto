from __future__ import annotations

import json
import shlex
import subprocess
import uuid
from pathlib import Path
from typing import Any

from app.core.state import get_derived_metrics, get_legal_actions
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings
from app.solvers.config import get_solver_config, resolve_resource_dir
from app.solvers.external_solver import ExternalSolverAdapter, SolverExecutionError
from app.solvers.models import SolverCapability, SolverInput
from app.solvers.parsers.texas_solver_parser import parse_texas_solver_decision
from app.solvers.translators.texas_solver_translator import translate_to_texas_solver_commands


class TexasSolverAdapter(ExternalSolverAdapter):
    name = "texas_solver"

    def explain_capability(self, situation: PokerSituation) -> SolverCapability:
        capability = super().explain_capability(situation)
        return capability.model_copy(update={"solver_name": self.name})

    def build_input(self, situation: PokerSituation, settings: SolverSettings = None) -> SolverInput:
        return super().build_input(situation, settings)

    def run(self, solver_input: SolverInput) -> Any:
        config = get_solver_config()
        if not config.command:
            raise SolverExecutionError("TexasSolver command is not configured.")

        run_dir = Path(config.run_root).resolve() / f"texas_solver_{uuid.uuid4().hex}"
        run_dir.mkdir(parents=True, exist_ok=True)

        commands = self.build_commands(solver_input)
        input_path = run_dir / "commands.txt"
        output_path = run_dir / config.output_filename
        stdout_path = run_dir / "stdout.log"
        stderr_path = run_dir / "stderr.log"
        with input_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(commands)

        command = _split_command(config.command)
        input_mode = config.input_mode
        resource_dir = resolve_resource_dir(config)

        if input_mode == "cli_args":
            command = command + ["-i", str(input_path)]
            if resource_dir:
                command = command + ["-r", resource_dir]
            command = command + ["-m", "holdem"]
            process_input = None
        elif input_mode == "stdin":
            process_input = commands
        elif input_mode == "file_arg":
            command = command + [str(input_path)]
            process_input = None
        else:
            raise SolverExecutionError(f"Unsupported TexasSolver input mode: {input_mode}")

        try:
            process = subprocess.run(
                command,
                cwd=str(run_dir),
                input=process_input,
                capture_output=True,
                text=True,
                timeout=config.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise SolverExecutionError(
                f"TexasSolver process timed out after {config.timeout_seconds} seconds. "
                f"Run directory: {run_dir}"
            ) from exc
        except OSError as exc:
            raise SolverExecutionError(f"TexasSolver process could not start: {exc}") from exc

        stdout_path.write_text(process.stdout or "", encoding="utf-8")
        stderr_path.write_text(process.stderr or "", encoding="utf-8")

        if process.returncode != 0:
            message = (process.stderr or process.stdout or "TexasSolver process failed.").strip()
            raise SolverExecutionError(f"{message[:800]} Run directory: {run_dir}")

        if output_path.exists():
            try:
                payload = json.loads(output_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise SolverExecutionError(f"TexasSolver wrote invalid JSON: {output_path}") from exc
            return _raw_payload(payload, run_dir, input_path, output_path, stdout_path, stderr_path)

        try:
            payload = json.loads(process.stdout)
        except json.JSONDecodeError as exc:
            raise SolverExecutionError(
                f"TexasSolver finished but no JSON output was found at {output_path}. "
                f"Run directory: {run_dir}"
            ) from exc
        return _raw_payload(payload, run_dir, input_path, None, stdout_path, stderr_path)

    def build_commands(self, solver_input: SolverInput) -> str:
        return translate_to_texas_solver_commands(solver_input)

    def parse_output(self, raw_output: Any, situation: PokerSituation) -> DecisionAnalysis:
        if isinstance(raw_output, str):
            raw_output = json.loads(raw_output)
        metadata = {}
        if isinstance(raw_output, dict) and "payload" in raw_output:
            metadata = {
                "run_dir": raw_output.get("run_dir"),
                "input_file": raw_output.get("input_file"),
                "output_file": raw_output.get("output_file"),
                "stdout_file": raw_output.get("stdout_file"),
                "stderr_file": raw_output.get("stderr_file"),
            }
            raw_output = raw_output["payload"]
        parsed = parse_texas_solver_decision(raw_output, situation)
        evaluations = parsed.evaluations
        if parsed.metadata.get("has_real_ev"):
            evaluations.sort(key=lambda item: item.ev_bb, reverse=True)
        else:
            evaluations.sort(key=lambda item: item.frequency_percent, reverse=True)
        return DecisionAnalysis(
            source="solver",
            recommended_action=evaluations[0],
            legal_actions=get_legal_actions(situation),
            action_evaluations=evaluations,
            metrics=get_derived_metrics(situation),
            confidence=0.8,
            explanation=parsed.explanation,
            metadata={
                "solver_name": self.name,
                "solver_kind": "texas_solver",
                "real_solver": True,
                **parsed.metadata,
                **metadata,
            },
        )


def _raw_payload(
    payload: Any,
    run_dir: Path,
    input_path: Path,
    output_path: Path | None,
    stdout_path: Path,
    stderr_path: Path,
) -> dict[str, Any]:
    return {
        "payload": payload,
        "run_dir": str(run_dir),
        "input_file": str(input_path),
        "output_file": str(output_path) if output_path else None,
        "stdout_file": str(stdout_path),
        "stderr_file": str(stderr_path),
    }


def _split_command(command: str) -> list[str]:
    return [part.strip('"') for part in shlex.split(command, posix=False)]
