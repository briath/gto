from fastapi.testclient import TestClient

from app.main import app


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


def create_config(name="phase16"):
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


def test_batch_solve_can_be_created_from_library_spots():
    spot = create_spot(board=["Qh", "7s", "3d"])
    config = create_config()

    response = client.post(
        "/batch-solve",
        json={"name": "phase16 create", "spot_ids": [spot["spot_id"]], "config_id": config["config_id"]},
    )

    assert response.status_code == 200
    batch = response.json()
    assert batch["status"] == "queued"
    assert batch["total_count"] == 1
    assert batch["queued_count"] == 1

    summary = client.get(f"/batch-solve/{batch['id']}")
    assert summary.status_code == 200
    assert summary.json()["items"][0]["spot_id"] == spot["spot_id"]


def test_batch_solve_runs_queued_item_and_writes_solution_record():
    spot = create_spot(board=["Jh", "8s", "2d"])
    config = create_config("phase16 run")
    created = client.post(
        "/batch-solve",
        json={
            "name": "phase16 run",
            "spot_ids": [spot["spot_id"]],
            "config_id": config["config_id"],
            "skip_existing": False,
        },
    ).json()

    response = client.post(f"/batch-solve/{created['id']}/run", json={"max_items": 1})

    assert response.status_code == 200
    batch = response.json()
    assert batch["status"] == "done"
    assert batch["done_count"] == 1
    assert batch["failed_count"] == 0

    items = client.get(f"/batch-solve/{created['id']}/items").json()
    assert items[0]["status"] == "done"
    solution = client.get(f"/spot-library/solutions/{items[0]['solution_id']}")
    assert solution.status_code == 200
    assert solution.json()["status"] == "done"


def test_batch_solve_skips_existing_done_solution_when_requested():
    spot = create_spot(board=["Th", "6s", "4d"])
    config = create_config("phase16 skip")
    created = client.post(
        "/batch-solve",
        json={
            "name": "phase16 seed",
            "spot_ids": [spot["spot_id"]],
            "config_id": config["config_id"],
            "skip_existing": False,
        },
    ).json()
    assert client.post(f"/batch-solve/{created['id']}/run", json={"max_items": 1}).status_code == 200

    response = client.post(
        "/batch-solve",
        json={"name": "phase16 skip", "spot_ids": [spot["spot_id"]], "config_id": config["config_id"]},
    )

    assert response.status_code == 200
    batch = response.json()
    assert batch["status"] == "done"
    assert batch["skipped_count"] == 1
    assert batch["queued_count"] == 0


def test_batch_solve_marks_unsupported_spot_failed():
    players = [
        {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
        {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
        {"seat": 2, "stack": 35.0, "is_active": True, "position": "SB"},
    ]
    spot = create_spot(board=["9h", "5s", "2d"], players=players)
    config = create_config("phase16 failed")
    created = client.post(
        "/batch-solve",
        json={
            "name": "phase16 failed",
            "spot_ids": [spot["spot_id"]],
            "config_id": config["config_id"],
            "skip_existing": False,
        },
    ).json()

    response = client.post(f"/batch-solve/{created['id']}/run", json={"max_items": 1})

    assert response.status_code == 200
    batch = response.json()
    assert batch["status"] == "failed"
    assert batch["failed_count"] == 1
    assert batch["last_error"]


def test_batch_solve_rejects_unknown_spot_or_config():
    config = create_config("phase16 missing")
    missing_spot = client.post(
        "/batch-solve",
        json={"name": "bad spot", "spot_ids": ["missing"], "config_id": config["config_id"]},
    )
    missing_config = client.post(
        "/batch-solve",
        json={"name": "bad config", "spot_ids": [create_spot(board=["Ah", "8s", "3d"])["spot_id"]], "config_id": "missing"},
    )

    assert missing_spot.status_code == 404
    assert missing_config.status_code == 404
