from fastapi.testclient import TestClient

from app.main import app
from app.workers.batch_worker import run_worker_once


client = TestClient(app)


def situation_data(board=None, players=None):
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": board or ["Qh", "7s", "3d"],
        "players": players
        or [
            {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1.0,
        "ante": 0.0,
        "pot_size": 6.5,
        "current_bet": 0.0,
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def create_spot(board=None, players=None):
    response = client.post("/spot-library/spots", json={"situation": situation_data(board=board, players=players)})
    assert response.status_code == 200
    return response.json()


def create_config(name="phase17"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": {
                "ip_range": "AA,AKs",
                "oop_range": "QQ,JTs",
                "bet_sizes": [0.33],
                "raise_sizes": [2.5],
                "max_iteration": 10,
            },
            "name": name,
            "solver_kind": "fake_external_solver",
        },
    )
    assert response.status_code == 200
    return response.json()


def create_batch(board=None, players=None):
    spot = create_spot(board=board, players=players)
    config = create_config(f"phase17-{spot['spot_id'][-8:]}")
    response = client.post(
        "/batch-solve",
        json={
            "name": "phase17 batch",
            "spot_ids": [spot["spot_id"]],
            "config_id": config["config_id"],
            "skip_existing": False,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_worker_once_processes_queued_batch_and_sets_progress():
    batch = create_batch(board=["Kh", "7s", "2d"])

    result = run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker")

    assert result.processed_batches == 1
    assert result.processed_items == 1
    summary = client.get(f"/batch-solve/{batch['id']}").json()
    assert summary["batch"]["status"] == "done"
    assert summary["batch"]["progress_percent"] == 100.0
    assert summary["batch"]["last_processed_spot_id"] == summary["items"][0]["spot_id"]
    assert summary["items"][0]["attempt_count"] == 1
    assert summary["items"][0]["worker_id"] is None


def test_pause_and_resume_control_worker_pickup():
    batch = create_batch(board=["Kd", "8s", "2c"])

    paused = client.post(f"/batch-solve/{batch['id']}/pause")
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    result = run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker")
    assert result.processed_items == 0

    resumed = client.post(f"/batch-solve/{batch['id']}/resume")
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "queued"

    result = run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker")
    assert result.processed_items == 1


def test_cancel_marks_queued_items_cancelled_and_prevents_worker_run():
    batch = create_batch(board=["Kc", "9s", "2h"])

    cancelled = client.post(f"/batch-solve/{batch['id']}/cancel")

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["cancelled_count"] == 1
    result = run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker")
    assert result.processed_items == 0
    items = client.get(f"/batch-solve/{batch['id']}/items").json()
    assert items[0]["status"] == "cancelled"


def test_retry_failed_returns_items_to_queue_then_worker_fails_again_for_bad_spot():
    players = [
        {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
        {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
        {"seat": 2, "stack": 35.0, "is_active": True, "position": "SB"},
    ]
    batch = create_batch(board=["Ks", "9h", "3d"], players=players)
    assert run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker").processed_items == 1
    failed = client.get(f"/batch-solve/{batch['id']}").json()
    assert failed["batch"]["status"] == "failed"
    assert failed["items"][0]["attempt_count"] == 1

    retried = client.post(f"/batch-solve/{batch['id']}/retry-failed")
    assert retried.status_code == 200
    assert retried.json()["queued_count"] == 1

    assert run_worker_once(batch_id=batch["id"], max_items=1, worker_id="test-worker").processed_items == 1
    failed_again = client.get(f"/batch-solve/{batch['id']}").json()
    assert failed_again["batch"]["status"] == "failed"
    assert failed_again["items"][0]["attempt_count"] == 2
