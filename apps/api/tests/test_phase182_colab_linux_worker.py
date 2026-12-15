import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_linux_worker_build_and_runner_scripts_are_present():
    build = (ROOT / "scripts" / "build_texas_solver_linux.sh").read_text(encoding="utf-8")
    run = (ROOT / "scripts" / "run_remote_solver_linux.sh").read_text(encoding="utf-8")

    assert "cmake --build" in build
    assert "vendor_bin/texas_solver_linux" in build
    assert "REAL_SOLVER_ENABLED=true" in run
    assert "solve_remote_solver_bundle.py" in run


def test_colab_notebook_builds_linux_solver_and_downloads_result():
    notebook = json.loads((ROOT / "notebooks" / "pokerbot_colab_solver_worker.ipynb").read_text(encoding="utf-8"))
    source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"])

    assert "scripts/build_texas_solver_linux.sh" in source
    assert "scripts/run_remote_solver_linux.sh" in source
    assert "files.download" in source
