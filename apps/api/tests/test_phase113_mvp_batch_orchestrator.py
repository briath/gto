from fastapi.testclient import TestClient

from app.db.repositories import (
    create_or_get_solver_config_version,
    list_batch_solve_jobs,
    list_spot_packs,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config():
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(), "phase113", "texas_solver", None).config_id


def _pack_count():
    with SessionLocal() as db:
        return len(list_spot_packs(db))


def _batch_count():
    with SessionLocal() as db:
        return len(list_batch_solve_jobs(db))


def test_mvp_missing_batch_dry_run_does_not_create_pack_or_batch():
    config_id = _create_config()

    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 113 dry run",
            "max_cells": 3,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["pack"] is None
    assert body["batch"] is None
    assert body["generated_count"] > 0
    assert body["queued_count"] + body["skipped_count"] == body["generated_count"]
    assert _pack_count() == 0
    assert _batch_count() == 0


def test_mvp_missing_batch_creates_pack_and_batch():
    config_id = _create_config()

    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 113 batch",
            "max_cells": 3,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "skip_existing": True,
            "dry_run": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is False
    assert body["pack"]["position_family"] == "BTN_vs_BB"
    assert body["batch"]["total_count"] == body["generated_count"]
    assert body["queued_count"] + body["skipped_count"] == body["generated_count"]
    assert body["next_step"]
    assert _pack_count() == 1
    assert _batch_count() == 1

    coverage = client.get("/mvp/coverage").json()
    assert coverage["covered_cells"] > 0


def test_mvp_missing_batch_missing_config_returns_404():
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={"config_id": "missing_config", "dry_run": True},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Solver config not found"


def test_mvp_missing_batch_response_exposes_generation_plan_and_samples():
    config_id = _create_config()

    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "max_cells": 2,
            "boards_per_cell": 1,
            "hands_per_cell": 1,
            "skip_existing": True,
            "dry_run": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["selected_cells"]
    assert body["generation_request"]["action_line_template_id"] == "flop_probe_check_to_ip"
    assert body["sample_spots"]
    assert body["new_spot_count"] == body["generated_count"]
