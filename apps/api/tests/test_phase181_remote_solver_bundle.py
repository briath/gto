import json
from pathlib import Path

import pytest

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_solver_bundle import SOLVER_EXPORTER_REVISION, export_remote_solver_bundle, import_remote_solver_results, release_remote_solver_bundle, solve_remote_bundle
from app.db.repositories import get_batch_solve_job, list_batch_solve_items, list_solution_records
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_remote_bundle_export_solve_import_is_idempotent(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"
    result_path = tmp_path / "result.json"

    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        bundle = export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=2, worker_id="test-remote")

    assert bundle["schema"] == "pokerbot.remote-solver-bundle.v1"
    assert bundle["solver_exporter_revision"] == SOLVER_EXPORTER_REVISION
    assert bundle["task_count"] == 2
    assert bundle["lease_expires_at"]

    result = solve_remote_bundle(bundle_path, result_path, adapter=ExternalSolverAdapter(), workers=2)

    assert result["schema"] == "pokerbot.remote-solver-result.v1"
    assert result["solver_exporter_revision"] == SOLVER_EXPORTER_REVISION
    assert result["workers"] == 2
    assert result["solve_duration_seconds"] >= 0
    assert result["done_count"] == 2
    assert result["failed_count"] == 0
    assert all(item["duration_seconds"] >= 0 for item in result["results"])

    with SessionLocal() as db:
        first_import = import_remote_solver_results(db, result_path)
        second_import = import_remote_solver_results(db, result_path)
        batch = get_batch_solve_job(db, build.batch_id)
        solutions = list_solution_records(db)

    assert first_import["imported_count"] == 2
    assert first_import["failed_count"] == 0
    assert second_import["imported_count"] == 0
    assert second_import["skipped_count"] == 2
    assert batch.done_count == 2
    assert len(solutions) == 2


def test_abandoned_remote_bundle_can_be_released_immediately(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"

    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1, worker_id="test-release")
        released = release_remote_solver_bundle(db, bundle_path)
        items = list_batch_solve_items(db, build.batch_id)

    assert released["released_count"] == 1
    assert released["skipped_count"] == 0
    assert [item.status for item in items] == ["queued", "queued"]


def test_old_remote_bundle_can_be_released_but_not_solved(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"
    result_path = tmp_path / "result.json"

    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=1)
        export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1, worker_id="test-old")
        payload = json.loads(bundle_path.read_text(encoding="utf-8"))
        payload.pop("solver_exporter_revision")
        bundle_path.write_text(json.dumps(payload), encoding="utf-8")

        with pytest.raises(ValueError, match="exporter revision is not current"):
            solve_remote_bundle(bundle_path, result_path, adapter=ExternalSolverAdapter())

        released = release_remote_solver_bundle(db, bundle_path)

    assert released["released_count"] == 1


def test_old_remote_result_cannot_be_imported(tmp_path):
    result_path = tmp_path / "result.json"
    result_path.write_text(json.dumps({"schema": "pokerbot.remote-solver-result.v1"}), encoding="utf-8")

    with SessionLocal() as db:
        with pytest.raises(ValueError, match="exporter revision is not current"):
            import_remote_solver_results(db, result_path)
