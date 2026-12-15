from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.db.repositories import (
    claim_next_mvp_run_job,
    claim_specific_mvp_run_job,
    clear_mvp_run_claim,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    get_mvp_run_job,
    release_expired_mvp_run_claims,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config() -> str:
    with SessionLocal() as db:
        return create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase123", "fake_external_solver", None).config_id


def _create_mvp_batch() -> int:
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 123 MVP batch",
            "max_cells": 2,
            "boards_per_cell": 1,
            "hands_per_cell": 2,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _create_run(batch_id=None) -> int:
    target_batch_id = batch_id or _create_mvp_batch()
    with SessionLocal() as db:
        run = create_mvp_run_job(
            db,
            batch_id=target_batch_id,
            max_chunks=1,
            max_items_per_chunk=1,
            retry_failed=False,
            stop_on_error=False,
            stop_when_queue_empty=True,
        )
        return run.id


def test_claim_next_prevents_second_worker_from_getting_same_job():
    run_id = _create_run()

    with SessionLocal() as db:
        first = claim_next_mvp_run_job(db, "worker-a", lease_seconds=120)
        second = claim_next_mvp_run_job(db, "worker-b", lease_seconds=120)

    assert first.id == run_id
    assert first.claimed_by == "worker-a"
    assert first.attempt_count == 1
    assert second is None


def test_expired_claim_becomes_claimable_again():
    run_id = _create_run()

    with SessionLocal() as db:
        first = claim_next_mvp_run_job(db, "worker-a", lease_seconds=120)
        first.claim_expires_at = datetime.utcnow() - timedelta(seconds=1)
        db.commit()
        released = release_expired_mvp_run_claims(db)
        second = claim_next_mvp_run_job(db, "worker-b", lease_seconds=120)

    assert released == 1
    assert second.id == run_id
    assert second.claimed_by == "worker-b"
    assert second.attempt_count == 2


def test_claim_specific_respects_live_claim_owner():
    run_id = _create_run()

    with SessionLocal() as db:
        claim_next_mvp_run_job(db, "worker-a", lease_seconds=120)
        blocked = claim_specific_mvp_run_job(db, run_id, "api-execute", lease_seconds=120)
        same_owner = claim_specific_mvp_run_job(db, run_id, "worker-a", lease_seconds=120)

    assert blocked is None
    assert same_owner is not None
    assert same_owner.claimed_by == "worker-a"


def test_api_execute_claims_as_api_execute_and_clears_after_done():
    run_id = _create_run()

    response = client.post(f"/mvp/run-jobs/{run_id}/execute")

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["status"] == "done"
    assert body["run"]["claimed_by"] is None
    assert body["run"]["attempt_count"] == 1


def test_run_job_read_exposes_claim_fields():
    run_id = _create_run()
    with SessionLocal() as db:
        claim_next_mvp_run_job(db, "worker-a", lease_seconds=120)

    response = client.get(f"/mvp/run-jobs/{run_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["run"]["claimed_by"] == "worker-a"
    assert body["run"]["claim_expires_at"] is not None
    assert body["run"]["attempt_count"] == 1
    assert body["run"]["is_claim_expired"] is False
