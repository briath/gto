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
        explanation="phase27",
    )


def save_solution(name="phase27"):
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


def create_mark(mark_type="review", name="phase27"):
    saved = save_solution(name)
    response = client.post(
        "/study-marks",
        json={
            "spot_id": saved["spot"]["spot_id"],
            "config_id": saved["config"]["config_id"],
            "mark_type": mark_type,
            "note": mark_type,
        },
    )
    assert response.status_code == 200
    return response.json(), saved


def test_progress_zero_state_with_unmatched_filter():
    response = client.post("/study-review/progress", json={"mark_types": ["favorite"], "statuses": ["archived"]})

    assert response.status_code == 200
    body = response.json()
    assert body["total_marks"] == 0
    assert body["average_review_count"] == 0.0
    assert body["top_due_items"] == []


def test_progress_counts_statuses_due_and_daily_reviews():
    review, _ = create_mark("review", "phase27 review")
    hard, _ = create_mark("hard", "phase27 hard")
    mistake, _ = create_mark("mistake", "phase27 mistake")

    client.post(f"/study-review/{review['id']}/action", json={"action": "done"})
    client.post(f"/study-review/{hard['id']}/action", json={"action": "later"})
    client.post(f"/study-review/{mistake['id']}/action", json={"action": "again"})

    response = client.post("/study-review/progress", json={"mark_types": ["review", "hard", "mistake"], "statuses": []})

    assert response.status_code == 200
    body = response.json()
    assert body["total_marks"] >= 3
    assert body["done_count"] >= 1
    assert body["snoozed_count"] >= 1
    assert body["due_count"] >= 1
    assert body["reviewed_count"] >= 3
    assert body["daily_review_counts"]
    assert body["mark_type_distribution"]["mistake"] >= 1


def test_progress_context_distributions_and_top_due_items():
    mark, _ = create_mark("mistake", "phase27 context")
    response = client.post("/study-review/progress", json={"mark_types": ["mistake"], "statuses": ["open"]})

    assert response.status_code == 200
    body = response.json()
    assert body["street_distribution"]["flop"] >= 1
    assert sum(body["position_family_distribution"].values()) >= 1
    assert body["top_due_items"]
    assert any(item["mark"]["id"] == mark["id"] for item in body["top_due_items"])


def test_progress_filters_by_mark_type_and_status():
    favorite, _ = create_mark("favorite", "phase27 favorite")
    client.post(f"/study-review/{favorite['id']}/action", json={"action": "archive"})

    archived = client.post("/study-review/progress", json={"mark_types": ["favorite"], "statuses": ["archived"]})
    open_favorites = client.post("/study-review/progress", json={"mark_types": ["favorite"], "statuses": ["open"]})

    assert archived.status_code == 200
    assert open_favorites.status_code == 200
    assert archived.json()["archived_count"] >= 1
    assert all(item["mark"]["status"] == "open" for item in open_favorites.json()["top_due_items"])
