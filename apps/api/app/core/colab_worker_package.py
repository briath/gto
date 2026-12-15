from __future__ import annotations

from pathlib import Path
from typing import Iterable, List
from zipfile import ZIP_DEFLATED, ZipFile


PACKAGE_ROOT = "PokerBOT"
INCLUDED_PATHS = (
    "apps/api/app",
    "apps/api/requirements-worker.txt",
    "scripts/build_texas_solver_linux.sh",
    "scripts/run_remote_solver_linux.sh",
    "scripts/solve_remote_solver_bundle.py",
    "third_party/solvers/TexasSolver-console",
)
EXCLUDED_PARTS = {".git", ".idea", "__pycache__", "build", "install", "solver_runs"}


def create_colab_worker_package(root: Path, output_path: Path) -> List[str]:
    root = root.resolve()
    files = sorted(_iter_package_files(root))
    if not files:
        raise ValueError("No Colab worker files were found.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            relative = path.relative_to(root).as_posix()
            archive.write(path, f"{PACKAGE_ROOT}/{relative}")
    return [path.relative_to(root).as_posix() for path in files]


def _iter_package_files(root: Path) -> Iterable[Path]:
    for relative in INCLUDED_PATHS:
        path = root / relative
        if path.is_file():
            yield path
            continue
        if not path.exists():
            raise ValueError(f"Required Colab worker path is missing: {relative}")
        for child in path.rglob("*"):
            if child.is_file() and _is_allowed(child.relative_to(root)):
                yield child


def _is_allowed(relative: Path) -> bool:
    if EXCLUDED_PARTS.intersection(relative.parts):
        return False
    return relative.suffix not in {".pyc", ".db", ".log"}
