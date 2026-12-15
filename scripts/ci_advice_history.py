from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_WORKFLOW = "Advice Quality Gate"
DEFAULT_ARTIFACT = "advice-quality-history"
DEFAULT_HISTORY = "reports/advice_quality_gate_history.json"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Best-effort CI helper for advice quality gate history artifacts.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare = subparsers.add_parser("prepare", help="Download the latest previous advice history artifact if available.")
    prepare.add_argument("--workflow", default=DEFAULT_WORKFLOW)
    prepare.add_argument("--artifact-name", default=DEFAULT_ARTIFACT)
    prepare.add_argument("--history-json", default=DEFAULT_HISTORY)
    prepare.add_argument("--limit", type=int, default=20)

    summarize = subparsers.add_parser("summarize", help="Print a compact summary of the local advice history file.")
    summarize.add_argument("--history-json", default=DEFAULT_HISTORY)

    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.command == "prepare":
        result = prepare_history(args.workflow, args.artifact_name, args.history_json, args.limit)
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "summarize":
        print(json.dumps(summarize_history(args.history_json), indent=2))
        return 0
    return 2


def prepare_history(workflow: str, artifact_name: str, history_json: str, limit: int = 20) -> Dict[str, Any]:
    history_path = Path(history_json)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("gh") is None:
        return {"status": "skipped", "reason": "GitHub CLI is not available.", "history_json": history_json}
    runs = list_candidate_runs(workflow, limit)
    if not runs:
        return {"status": "not_found", "reason": "No previous successful workflow runs found.", "history_json": history_json}
    for run in runs:
        download = download_artifact(run["databaseId"], artifact_name, history_path.parent)
        if not download["ok"]:
            continue
        if history_path.exists():
            return {
                "status": "downloaded",
                "run_id": run["databaseId"],
                "run_number": run.get("number"),
                "history_json": str(history_path),
            }
    return {"status": "not_found", "reason": "No downloadable advice history artifact found.", "history_json": history_json}


def list_candidate_runs(workflow: str, limit: int) -> List[Dict[str, Any]]:
    current_run_id = os.getenv("GITHUB_RUN_ID")
    command = [
        "gh",
        "run",
        "list",
        "--workflow",
        workflow,
        "--status",
        "success",
        "--limit",
        str(limit),
        "--json",
        "databaseId,number,status,conclusion,createdAt",
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        return []
    try:
        runs = json.loads(completed.stdout or "[]")
    except json.JSONDecodeError:
        return []
    return [run for run in runs if str(run.get("databaseId")) != str(current_run_id)]


def download_artifact(run_id: Any, artifact_name: str, destination: Path) -> Dict[str, Any]:
    command = ["gh", "run", "download", str(run_id), "-n", artifact_name, "-D", str(destination)]
    completed = subprocess.run(command, capture_output=True, text=True)
    return {"ok": completed.returncode == 0, "stderr": completed.stderr, "stdout": completed.stdout}


def summarize_history(history_json: str) -> Dict[str, Any]:
    path = Path(history_json)
    if not path.exists():
        return {"exists": False, "run_count": 0, "history_json": history_json}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"exists": True, "valid": False, "error": str(exc), "history_json": history_json}
    runs = data.get("runs") if isinstance(data, dict) else []
    runs = runs if isinstance(runs, list) else []
    latest = runs[-1] if runs else {}
    return {
        "exists": True,
        "valid": True,
        "run_count": len(runs),
        "latest_status": latest.get("status"),
        "latest_generated_at": latest.get("generated_at"),
        "history_json": history_json,
    }


if __name__ == "__main__":
    raise SystemExit(main())
