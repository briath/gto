from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List


def build_training_refresh_commands() -> List[List[str]]:
    python = sys.executable
    return [
        [python, "scripts/export_solver_training_dataset.py"],
        [
            python,
            "scripts/audit_solver_training_dataset.py",
            "--with-shadow",
            "--split-dir",
            "datasets/solver_training/shadow_splits",
            "--manifest",
            "datasets/solver_training/shadow_audit.manifest.json",
        ],
        [
            python,
            "scripts/train_approx_mlp_model.py",
            "--input",
            "datasets/solver_training/shadow_splits/train.jsonl",
            "--output",
            "models/approx_mlp/btn_vs_bb_flop_corrected_v1.joblib",
            "--max-iter",
            "1200",
        ],
        [
            python,
            "scripts/evaluate_approx_mlp_model.py",
            "--model",
            "models/approx_mlp/btn_vs_bb_flop_corrected_v1.joblib",
            "--input",
            "datasets/solver_training/shadow_splits/test.jsonl",
            "--output",
            "reports/approx_mlp_corrected_v1_test_evaluation.json",
        ],
        [
            python,
            "scripts/compare_approx_model_dataset.py",
            "--model",
            "models/approx_mlp/btn_vs_bb_flop_corrected_v1.joblib",
            "--dataset",
            "datasets/solver_training/shadow_splits/test.jsonl",
            "--output",
            "reports/approx_mlp_corrected_v1_exact_comparison.json",
        ],
        [
            python,
            "scripts/check_approx_model_quality.py",
            "--input",
            "reports/approx_mlp_corrected_v1_test_evaluation.json",
            "--output",
            "reports/approx_mlp_corrected_v1_quality_gate.json",
        ],
        [
            python,
            "scripts/create_approx_model_manifest.py",
            "--model",
            "models/approx_mlp/btn_vs_bb_flop_corrected_v1.joblib",
            "--split-dir",
            "datasets/solver_training/shadow_splits",
            "--report",
            "reports/approx_mlp_corrected_v1_test_evaluation.json",
            "--report",
            "reports/approx_mlp_corrected_v1_exact_comparison.json",
            "--report",
            "reports/approx_mlp_corrected_v1_quality_gate.json",
            "--output",
            "models/approx_mlp/btn_vs_bb_flop_corrected_v1.manifest.json",
        ],
    ]


def run_training_refresh(root: Path) -> Dict[str, Any]:
    steps = []
    for command in build_training_refresh_commands():
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True)
        step = {
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
        steps.append(step)
        is_quality_gate = "scripts/check_approx_model_quality.py" in command
        if completed.returncode != 0 and not (is_quality_gate and completed.returncode == 1):
            return {"status": "failed", "steps": steps}
    quality_gate = steps[-2]
    return {
        "status": "completed_offline",
        "quality_gate_passed": quality_gate["returncode"] == 0,
        "api_fallback_enabled": False,
        "steps": steps,
    }
