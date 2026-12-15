import json

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def create_config(name="phase30"):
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


def create_pack(name="phase30"):
    config = create_config(name)
    response = client.post(
        "/spot-packs/generate",
        json={
            "name": name,
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair", "air"],
            "runout_textures": ["overcard"],
            "max_boards": 2,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )
    assert response.status_code == 200
    return response.json()


def create_pack_mark(pack, item_index=0, mark_type="mistake"):
    response = client.post(
        "/study-marks",
        json={
            "spot_id": pack["items"][item_index]["spot_id"],
            "config_id": pack["pack"]["config_id"],
            "mark_type": mark_type,
            "note": f"phase30 {mark_type}",
        },
    )
    assert response.status_code == 200
    return response.json()


def analysis_payload(action=LegalActionType.BET, amount=4.5):
    best = ActionEvaluation(
        action_type=action,
        amount=amount,
        label=f"{action.value} {amount}",
        ev_bb=2.4,
        profitability_percent=12.0,
        frequency_percent=65.0,
        verdict=Verdict.BEST,
    )
    check = ActionEvaluation(
        action_type=LegalActionType.CHECK,
        amount=0,
        label="Check",
        ev_bb=0.4,
        profitability_percent=2.0,
        frequency_percent=35.0,
        verdict=Verdict.PLUS_EV,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=best,
        legal_actions=[],
        action_evaluations=[check, best],
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 10.8,
            "spr": 2.6,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.91,
        explanation="phase 30",
    ).model_dump(mode="json")


def save_solution_for_pack_item(pack, item_index=0):
    item = pack["items"][item_index]
    spot = client.get(f"/spot-library/spots/{item['spot_id']}").json()
    configs = client.get("/spot-library/configs").json()
    config = next(row for row in configs if row["config_id"] == pack["pack"]["config_id"])
    saved = client.post(
        "/spot-library/save-current",
        json={
            "situation": json.loads(spot["situation_json"]),
            "settings": json.loads(config["settings_json"]),
            "analysis": analysis_payload(),
            "solver_kind": config["solver_kind"],
            "solver_version": config["solver_version"],
            "config_name": "phase30 solved",
        },
    )
    assert saved.status_code == 200


def create_session(mark_types=None, limit=20, streets=None):
    payload = {
        "recommendation_request": {
            "period": "30d",
            "mark_types": mark_types or ["mistake", "hard", "review"],
            "streets": streets or [],
            "action_lines": [],
            "range_profiles": [],
            "include_done": False,
            "limit": limit,
        }
    }
    response = client.post("/study-review/drills/sessions", json=payload)
    assert response.status_code == 200
    return response.json()


def test_create_drill_session_from_recommendations_is_stable():
    pack = create_pack("phase30 session")
    create_pack_mark(pack, 0, "mistake")
    create_pack_mark(pack, 1, "hard")

    created = create_session(limit=2)
    fetched = client.get(f"/study-review/drills/sessions/{created['session']['session_id']}")

    assert fetched.status_code == 200
    body = fetched.json()
    assert body["session"]["status"] == "active"
    assert body["session"]["total_count"] == 2
    assert len(body["items"]) == 2
    assert body["current_item"]["id"] == body["items"][0]["id"]
    assert body["summary"]["pending_count"] == 2


def test_answer_drill_item_marks_correct_and_advances_session():
    pack = create_pack("phase30 correct")
    create_pack_mark(pack, 0, "mistake")
    save_solution_for_pack_item(pack, 0)
    session = create_session(mark_types=["mistake"], limit=1)
    item = session["current_item"]

    answer = client.post(
        f"/study-review/drills/sessions/{session['session']['session_id']}/items/{item['id']}/answer",
        json={"selected_action": "bet", "selected_amount": 4.5},
    )

    assert answer.status_code == 200
    body = answer.json()
    assert body["is_correct"] is True
    assert body["expected_action"] == "bet"
    assert body["item"]["status"] == "answered"
    assert body["session"]["status"] == "completed"
    assert body["summary"]["accuracy_percent"] == 100.0


def test_answer_drill_item_detects_wrong_action():
    pack = create_pack("phase30 wrong")
    create_pack_mark(pack, 0, "mistake")
    save_solution_for_pack_item(pack, 0)
    session = create_session(mark_types=["mistake"], limit=1)
    item = session["current_item"]

    answer = client.post(
        f"/study-review/drills/sessions/{session['session']['session_id']}/items/{item['id']}/answer",
        json={"selected_action": "check", "selected_amount": 0},
    )

    assert answer.status_code == 200
    body = answer.json()
    assert body["is_correct"] is False
    assert body["expected_action"] == "bet"
    assert body["summary"]["incorrect_count"] == 1
    assert body["summary"]["accuracy_percent"] == 0.0


def test_skip_drill_item_and_complete_session():
    pack = create_pack("phase30 skip")
    create_pack_mark(pack, 0, "review")
    session = create_session(mark_types=["review"], limit=1)
    item = session["current_item"]

    skipped = client.post(f"/study-review/drills/sessions/{session['session']['session_id']}/items/{item['id']}/skip")

    assert skipped.status_code == 200
    body = skipped.json()
    assert body["session"]["status"] == "completed"
    assert body["items"][0]["status"] == "skipped"
    assert body["summary"]["skipped_count"] == 1
    assert body["current_item"] is None


def test_empty_recommendations_create_completed_empty_session():
    session = create_session(streets=["river"], limit=5)

    assert session["session"]["status"] == "completed"
    assert session["session"]["total_count"] == 0
    assert session["items"] == []
    assert session["current_item"] is None
    assert session["summary"]["total_count"] == 0
