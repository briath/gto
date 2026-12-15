from zipfile import ZipFile
from pathlib import Path

from app.core.colab_worker_package import create_colab_worker_package


ROOT = Path(__file__).resolve().parents[3]


def test_colab_worker_package_contains_runtime_without_local_secrets(tmp_path):
    output = tmp_path / "worker.zip"

    files = create_colab_worker_package(ROOT, output)

    assert "scripts/build_texas_solver_linux.sh" in files
    assert "scripts/solve_remote_solver_bundle.py" in files
    with ZipFile(output) as archive:
        names = archive.namelist()
    assert "PokerBOT/apps/api/requirements-worker.txt" in names
    assert "PokerBOT/scripts/run_remote_solver_linux.sh" in names
    assert any(name.endswith("TexasSolver-console/CMakeLists.txt") for name in names)
    assert not any(".env" in name or name.endswith(".db") or "/.git/" in name or "/build/" in name for name in names)
