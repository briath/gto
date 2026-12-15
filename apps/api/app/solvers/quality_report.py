from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List

from app.core.solver_quality import attach_quality_metadata, evaluate_solver_quality
from app.models.schemas import DecisionAnalysis, PokerSituation
from app.solvers.registry import get_solver_adapter


DEFAULT_SPOTS_DIR = Path("apps/api/tests/fixtures/solver/spots")
DEFAULT_REPORT_PATH = Path("docs/reports/solver-quality-report.md")


def load_spots(spots_dir: Path = DEFAULT_SPOTS_DIR) -> List[tuple[str, PokerSituation]]:
    spots = []
    for path in sorted(spots_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        spots.append((path.stem, PokerSituation.model_validate(payload)))
    return spots


def build_quality_report(spots: Iterable[tuple[str, PokerSituation]]) -> str:
    adapter = get_solver_adapter()
    lines = [
        "# Solver Quality Report",
        "",
        f"Adapter: `{adapter.name}`",
        "",
    ]
    for spot_id, situation in spots:
        try:
            analysis = attach_quality_metadata(adapter.solve(situation), situation)
            quality = evaluate_solver_quality(analysis, situation)
            _append_spot_report(lines, spot_id, situation, analysis, quality.status, quality.warnings)
        except Exception as exc:  # pragma: no cover - report command should keep going across spots
            lines.extend(
                [
                    f"## Spot: {spot_id}",
                    "",
                    f"Status: `failed`",
                    "",
                    f"Error: `{str(exc)}`",
                    "",
                ]
            )
    return "\n".join(lines).rstrip() + "\n"


def write_quality_report(
    spots_dir: Path = DEFAULT_SPOTS_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
) -> Path:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_quality_report(load_spots(spots_dir)), encoding="utf-8")
    return report_path


def _append_spot_report(
    lines: List[str],
    spot_id: str,
    situation: PokerSituation,
    analysis: DecisionAnalysis,
    status: str,
    warnings: List[str],
) -> None:
    metadata = analysis.metadata or {}
    lines.extend(
        [
            f"## Spot: {spot_id}",
            "",
            f"Board: `{', '.join(situation.board_cards)}`",
            "",
            f"Quality status: `{status}`",
            "",
            f"EV source: `{metadata.get('ev_source', 'unknown')}`",
            "",
            "| Action | Frequency | EV bb | Verdict |",
            "|---|---:|---:|---|",
        ]
    )
    for action in analysis.action_evaluations:
        lines.append(
            f"| {action.label} | {action.frequency_percent:.2f}% | {action.ev_bb:+.4f} | {action.verdict.value} |"
        )
    if warnings:
        lines.extend(["", "Warnings:"])
        lines.extend(f"- {warning}" for warning in warnings)
    lines.append("")


if __name__ == "__main__":
    path = write_quality_report()
    print(f"Solver quality report written to {path}")
