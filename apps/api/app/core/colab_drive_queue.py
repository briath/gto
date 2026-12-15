from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict, List


PLAN_SCHEMA = "pokerbot.parallel-colab-plan.v1"
STAGING_SCHEMA = "pokerbot.colab-drive-staging.v1"


def stage_colab_drive_plan(
    *,
    plan_path: Path,
    source_dir: Path,
    drive_dir: Path,
) -> Dict[str, Any]:
    plan = _load_plan(plan_path)
    input_dir = drive_dir / "input"
    result_dir = drive_dir / "results"
    notebook_dir = drive_dir / "notebooks"
    for directory in (input_dir, result_dir, notebook_dir):
        directory.mkdir(parents=True, exist_ok=True)

    worker_zip = str(plan["worker_zip"])
    _copy_required(source_dir / worker_zip, input_dir / worker_zip)
    _copy_required(plan_path, input_dir / plan_path.name)

    lanes: List[Dict[str, Any]] = []
    for lane in plan["lanes"]:
        bundle_file = str(lane["bundle_file"])
        _copy_required(source_dir / bundle_file, input_dir / bundle_file)
        notebook_name = f"{lane['lane_id']}.drive.ipynb"
        notebook_path = notebook_dir / notebook_name
        notebook_path.write_text(
            json.dumps(_build_lane_notebook(bundle_file, int(lane["workers"])), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        lanes.append(
            {
                "lane_id": lane["lane_id"],
                "bundle_file": bundle_file,
                "expected_result_file": lane["expected_result_file"],
                "notebook_file": f"notebooks/{notebook_name}",
                "task_count": lane["task_count"],
                "workers": lane["workers"],
            }
        )

    manifest = {
        "schema": STAGING_SCHEMA,
        "plan_id": plan["plan_id"],
        "drive_cloud_path": "MyDrive/PokerBOT/remote_io",
        "input_dir": "input",
        "result_dir": "results",
        "lane_count": len(lanes),
        "lanes": lanes,
    }
    manifest_path = drive_dir / "drive-staging.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**manifest, "drive_dir": str(drive_dir), "manifest_file": str(manifest_path)}


def sync_colab_drive_results(*, drive_dir: Path, inbox_dir: Path) -> Dict[str, Any]:
    result_dir = drive_dir / "results"
    inbox_dir.mkdir(parents=True, exist_ok=True)
    if not result_dir.exists():
        return _sync_report(drive_dir, inbox_dir, [], [], [])

    copied: List[str] = []
    unchanged: List[str] = []
    conflicts: List[str] = []
    for source_path in sorted(result_dir.glob("*.result.json")):
        target_path = inbox_dir / source_path.name
        if not target_path.exists():
            shutil.copy2(source_path, target_path)
            copied.append(source_path.name)
        elif source_path.read_bytes() == target_path.read_bytes():
            unchanged.append(source_path.name)
        else:
            conflicts.append(source_path.name)
    return _sync_report(drive_dir, inbox_dir, copied, unchanged, conflicts)


def _sync_report(
    drive_dir: Path,
    inbox_dir: Path,
    copied: List[str],
    unchanged: List[str],
    conflicts: List[str],
) -> Dict[str, Any]:
    return {
        "schema": "pokerbot.colab-drive-result-sync.v1",
        "drive_dir": str(drive_dir),
        "inbox_dir": str(inbox_dir),
        "copied_file_count": len(copied),
        "unchanged_file_count": len(unchanged),
        "conflict_file_count": len(conflicts),
        "copied_files": copied,
        "unchanged_files": unchanged,
        "conflict_files": conflicts,
    }


def _copy_required(source_path: Path, target_path: Path) -> None:
    if not source_path.exists():
        raise FileNotFoundError(f"Required Colab input does not exist: {source_path}")
    shutil.copy2(source_path, target_path)


def _load_plan(plan_path: Path) -> Dict[str, Any]:
    payload = json.loads(plan_path.read_text(encoding="utf-8"))
    if payload.get("schema") != PLAN_SCHEMA:
        raise ValueError(f"Unsupported parallel Colab plan schema: {payload.get('schema')}")
    if not payload.get("lanes"):
        raise ValueError("Parallel Colab plan does not contain lanes.")
    return payload


def _build_lane_notebook(bundle_file: str, workers: int) -> Dict[str, Any]:
    cells = [
        _markdown_cell(
            "# PokerBOT Colab Drive worker\n"
            "Off-table exact-solver worker. Open this notebook in Colab and run all cells once."
        ),
        _code_cell(
            "from google.colab import drive\n"
            "drive.mount('/content/drive')\n"
            "import os, pathlib, shutil, subprocess, zipfile\n\n"
            "DRIVE_QUEUE = pathlib.Path('/content/drive/MyDrive/PokerBOT/remote_io')\n"
            f"BUNDLE_FILE = {bundle_file!r}\n"
            f"WORKERS = {workers}\n"
            "INPUT_DIR = DRIVE_QUEUE / 'input'\n"
            "RESULT_DIR = DRIVE_QUEUE / 'results'\n"
            "WORK_DIR = pathlib.Path('/content/pokerbot_worker')\n"
            "ZIP_PATH = INPUT_DIR / 'pokerbot_colab_worker.zip'\n"
            "RESULT_DIR.mkdir(parents=True, exist_ok=True)\n"
            "print({'bundle': BUNDLE_FILE, 'workers': WORKERS, 'drive_queue': str(DRIVE_QUEUE)})"
        ),
        _code_cell(
            "subprocess.run(['apt-get', 'update', '-qq'], check=True)\n"
            "subprocess.run(['apt-get', 'install', '-y', '-qq', 'build-essential', 'cmake', 'unzip'], check=True)\n"
            "if WORK_DIR.exists():\n"
            "    shutil.rmtree(WORK_DIR)\n"
            "WORK_DIR.mkdir(parents=True)\n"
            "with zipfile.ZipFile(ZIP_PATH) as archive:\n"
            "    archive.extractall(WORK_DIR)\n"
            "roots = list(WORK_DIR.rglob('scripts/build_texas_solver_linux.sh'))\n"
            "assert roots, 'PokerBOT scripts were not found in the Drive worker archive.'\n"
            "root = roots[0].parents[1]\n"
            "local_bundle = root / BUNDLE_FILE\n"
            "shutil.copy2(INPUT_DIR / BUNDLE_FILE, local_bundle)\n"
            "print({'worker_dir': str(root), 'bundle': str(local_bundle)})"
        ),
        _code_cell(
            "subprocess.run(['python', '-m', 'pip', 'install', '-q', '-r', 'apps/api/requirements-worker.txt'], cwd=root, check=True)\n"
            "subprocess.run(['chmod', '+x', 'scripts/build_texas_solver_linux.sh', 'scripts/run_remote_solver_linux.sh'], cwd=root, check=True)\n"
            "subprocess.run(['bash', 'scripts/build_texas_solver_linux.sh'], cwd=root, check=True)\n"
            "print('TexasSolver build ready')"
        ),
        _code_cell(
            "local_result = root / f'{pathlib.Path(BUNDLE_FILE).stem}.result.json'\n"
            "env = os.environ.copy()\n"
            "env['REMOTE_SOLVER_WORKERS'] = str(WORKERS)\n"
            "subprocess.run(\n"
            "    ['bash', 'scripts/run_remote_solver_linux.sh', str(local_bundle), str(local_result)],\n"
            "    cwd=root,\n"
            "    env=env,\n"
            "    check=True,\n"
            ")\n"
            "drive_result = RESULT_DIR / local_result.name\n"
            "shutil.copy2(local_result, drive_result)\n"
            "print({'uploaded_result': str(drive_result), 'bytes': drive_result.stat().st_size})"
        ),
    ]
    return {
        "cells": cells,
        "metadata": {
            "colab": {"provenance": [], "toc_visible": True},
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }


def _markdown_cell(source: str) -> Dict[str, Any]:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def _code_cell(source: str) -> Dict[str, Any]:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source.splitlines(keepends=True)}
