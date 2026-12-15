from fastapi.testclient import TestClient
from typing import Tuple

from app.db.repositories import (
    create_batch_solve_job,
    create_or_get_solver_config_version,
    create_or_get_spot_definition,
    get_batch_solve_job,
)
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import PokerSituation, SolverSettings


client = TestClient(app)


def _create_config(solver_kind="fake_external_solver") -> str:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(db, SolverSettings(max_iteration=5), "phase119", solver_kind, None)
        return config.config_id


def _create_mvp_batch(max_cells=3, hands_per_cell=2) -> int:
    config_id = _create_config()
    response = client.post(
        "/mvp/coverage/create-missing-batch",
        json={
            "config_id": config_id,
            "name": "Phase 119 MVP batch",
            "max_cells": max_cells,
            "boards_per_cell": 1,
            "hands_per_cell": hands_per_cell,
            "dry_run": False,
        },
    )
    assert response.status_code == 200
    return response.json()["batch"]["id"]


def _batch_counters(batch_id: int) -> Tuple[int, int, int]:
    with SessionLocal() as db:
        batch = get_batch_solve_job(db, batch_id)
        assert batch is not None
        return batch.queued_count, batch.done_count, batch.failed_count


def _non_mvp_situation() -> PokerSituation:
    return PokerSituation.model_validate(
        {
            "hero_cards": ["Ah", "Kh"],
            "board_cards": ["As", "7d", "2c"],
            "players": [
                {"seat": 0, "stack": 30, "is_active": True, "position": "CO"},
                {"seat": 1, "stack": 30, "is_active": True, "position": "BTN"},
            ],
            "hero_seat": 0,
            "acting_seat": 0,
            "button_seat": 1,
            "small_blind": 0.5,
            "big_blind": 1,
            "ante": 0,
            "pot_size": 6.5,
            "current_bet": 0,
            "street": "flop",
            "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
        }
    )


def _create_non_mvp_batch() -> int:
    config_id = _create_config()
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, _non_mvp_situation())
        batch = create_batch_solve_job(db, "Phase 119 non MVP", [spot.spot_id], config_id, True)
        return batch.id


def test_mvp_run_until_limit_missing_batch_returns_404():
    response = client.post("/mvp/batch/999999/run-until-limit", json={"max_chunks": 1, "max_items_per_chunk": 1})

    assert response.status_code == 404
    assert response.json()["detail"] == "Batch not found"


def test_mvp_run_until_limit_rejects_non_mvp_batch():
    batch_id = _create_non_mvp_batch()

    response = client.post(f"/mvp/batch/{batch_id}/run-until-limit", json={"max_chunks": 1, "max_items_per_chunk": 1})

    assert response.status_code == 400


def test_mvp_run_until_limit_dry_run_does_not_change_counters():
    batch_id = _create_mvp_batch(max_cells=2, hands_per_cell=2)
    before = _batch_counters(batch_id)

    response = client.post(
        f"/mvp/batch/{batch_id}/run-until-limit",
        json={"max_chunks": 3, "max_items_per_chunk": 2, "dry_run": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["iterations"] == []
    assert body["stopped_reason"] == "dry_run"
    assert body["total_processed_count"] == 0
    assert _batch_counters(batch_id) == before


def test_mvp_run_until_limit_runs_no_more_than_limits():
    batch_id = _create_mvp_batch(max_cells=5, hands_per_cell=3)

    response = client.post(
        f"/mvp/batch/{batch_id}/run-until-limit",
        json={"max_chunks": 2, "max_items_per_chunk": 2, "stop_when_queue_empty": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is False
    assert len(body["iterations"]) <= 2
    assert body["total_processed_count"] <= 4
    assert body["total_done_delta"] + body["total_failed_delta"] <= 4
    assert body["coverage_after"]["coverage_percent"] >= body["coverage_before"]["coverage_percent"]
    assert body["stopped_reason"] in {"max_chunks_reached", "queue_empty", "no_progress", "error"}
    assert body["next_step"]


def test_mvp_run_until_limit_stops_when_queue_empty():
    batch_id = _create_mvp_batch(max_cells=1, hands_per_cell=1)

    response = client.post(
        f"/mvp/batch/{batch_id}/run-until-limit",
        json={"max_chunks": 5, "max_items_per_chunk": 5, "stop_when_queue_empty": True},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["stopped_reason"] == "queue_empty"
    assert body["batch"]["queued_count"] == 0


def test_mvp_run_until_limit_validates_limits():
    batch_id = _create_mvp_batch()

    too_many_chunks = client.post(f"/mvp/batch/{batch_id}/run-until-limit", json={"max_chunks": 21})
    too_many_items = client.post(f"/mvp/batch/{batch_id}/run-until-limit", json={"max_items_per_chunk": 26})
    too_many_total = client.post(f"/mvp/batch/{batch_id}/run-until-limit", json={"max_chunks": 20, "max_items_per_chunk": 25})

    assert too_many_chunks.status_code == 422
    assert too_many_items.status_code == 422
    assert too_many_total.status_code == 422
