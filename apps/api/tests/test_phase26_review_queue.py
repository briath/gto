from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def situation_data():
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": ["Qh", "7s", "3d"],
        "players": [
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


def analysis():
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label="Bet 4.5",
        ev_bb=2.4,
        profitability_percent=12.0,
        frequency_percent=65.0,
        verdict=Verdict.BEST,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[],
        action_evaluations=[action],
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 6.5,
            "spr": 4.3,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.9,
        explanation="phase26",
    )


def save_solution(name="phase26"):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(),
            "settings": SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs").model_dump(mode="json"),
            "analysis": analysis().model_dump(mode="json"),
            "solver_kind": "fake_external_solver",
            "config_name": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def create_mark(mark_type="review", name="phase26"):
    saved = save_solution(name)
    response = client.post(
        "/study-marks",
        json={
            "spot_id": saved["spot"]["spot_id"],
            "config_id": saved["config"]["config_id"],
            "mark_type": mark_type,
            "note": f"{mark_type} note",
        },
    )
    assert response.status_code == 200
    return response.json(), saved


def queue(payload=None):
    response = client.post("/study-review/queue", json=payload or {})
    assert response.status_code == 200
    return response.json()


def test_review_queue_returns_open_marks_with_detail_context():
    mark, saved = create_mark("review", "phase26 queue")
    body = queue({"mark_types": ["review"], "status": "open", "limit": 10, "offset": 0})

    item = next(row for row in body["items"] if row["mark"]["id"] == mark["id"])
    assert item["mark"]["status"] == "open"
    assert item["mark"]["review_count"] == 0
    assert item["due_now"] is True
    assert item["detail"]["spot"]["spot_id"] == saved["spot"]["spot_id"]
    assert item["detail"]["recommended_action"]["label"] == "Bet 4.5"


def test_review_queue_filters_by_mark_type_and_orders_priority():
    hard, _ = create_mark("hard", "phase26 hard")
    mistake, _ = create_mark("mistake", "phase26 mistake")
    body = queue({"mark_types": ["hard", "mistake"], "status": "open", "limit": 20, "offset": 0})
    ids = [item["mark"]["id"] for item in body["items"]]

    assert mistake["id"] in ids
    assert hard["id"] in ids
    assert ids.index(mistake["id"]) < ids.index(hard["id"])


def test_review_actions_done_again_later_archive():
    mark, _ = create_mark("review", "phase26 actions")

    done = client.post(f"/study-review/{mark['id']}/action", json={"action": "done"})
    assert done.status_code == 200
    assert done.json()["status"] == "done"
    assert done.json()["review_count"] == 1
    assert done.json()["last_reviewed_at"] is not None

    again = client.post(f"/study-review/{mark['id']}/action", json={"action": "again"})
    assert again.status_code == 200
    assert again.json()["status"] == "open"
    assert again.json()["review_count"] == 2
    assert datetime.fromisoformat(again.json()["next_review_at"]) <= datetime.utcnow()

    later = client.post(f"/study-review/{mark['id']}/action", json={"action": "later"})
    assert later.status_code == 200
    assert later.json()["status"] == "snoozed"
    assert later.json()["review_count"] == 3
    assert datetime.fromisoformat(later.json()["next_review_at"]) > datetime.utcnow()

    open_due = queue({"mark_types": ["review"], "status": "snoozed", "due_only": True, "limit": 20, "offset": 0})
    assert all(item["mark"]["id"] != mark["id"] for item in open_due["items"])

    archived = client.post(f"/study-review/{mark['id']}/action", json={"action": "archive"})
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"


def test_review_action_unknown_mark_returns_404():
    response = client.post("/study-review/999999/action", json={"action": "done"})

    assert response.status_code == 404
