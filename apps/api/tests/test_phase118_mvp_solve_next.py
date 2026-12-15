from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, list_batch_solve_jobs
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config(solver_kind="fake_external_solver") -> str:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase118", solver_kind, None)
        return config.config_id


def _batch_count() -> int:
    with SessionLocal() as db:
        return len(list_batch_solve_jobs(db))


def test_mvp_solve_next_requires_existing_config():
    response = client.post(
        "/mvp/solve-next",
        json={
            "config_id": "missing",
            "max_cells": 1,
            "boards_per_cell": 1,
            "hands_per_cell": 1,
            "max_items": 1,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Solver config not found"


def test_mvp_solve_next_dry_run_does_not_create_batch():
    config_id = _create_config()

    response = client.post(
        "/mvp/solve-next",
        json={
            "config_id": config_id,
            "max_cells": 1,
            "boards_per_cell": 1,
            "hands_per_cell": 1,
            "max_items": 1,
            "dry_run": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["created_batch"] is False
    assert body["batch"] is None
    assert body["generated_count"] > 0
    assert body["processed_count"] == 0
    assert _batch_count() == 0


def test_mvp_solve_next_creates_batch_and_runs_first_chunk():
    config_id = _create_config()

    response = client.post(
        "/mvp/solve-next",
        json={
            "config_id": config_id,
            "max_cells": 2,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "max_items": 1,
            "retry_failed": False,
            "stop_on_error": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is False
    assert body["created_batch"] is True
    assert body["batch"]["id"] > 0
    assert body["pack"]["pack_id"]
    assert body["requested_max_items"] == 1
    assert body["processed_count"] <= 1
    assert body["done_delta"] + body["failed_delta"] <= 1
    assert body["coverage_before"]["scope_id"] == "mvp_btn_bb_srp_flop_30_40bb_v1"
    assert body["coverage_after"]["coverage_percent"] >= body["coverage_before"]["coverage_percent"]
    assert body["next_step"]


def test_mvp_solve_next_validates_max_items_limit():
    config_id = _create_config()

    response = client.post(
        "/mvp/solve-next",
        json={
            "config_id": config_id,
            "max_cells": 1,
            "boards_per_cell": 1,
            "hands_per_cell": 1,
            "max_items": 26,
        },
    )

    assert response.status_code == 422
