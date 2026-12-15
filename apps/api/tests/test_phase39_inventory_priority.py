from fastapi.testclient import TestClient

from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict
from app.main import app


client = TestClient(app)


def situation_data(board_cards=None, hero_cards=None):
    return {
        "hero_cards": hero_cards or ["As", "Qs"],
        "board_cards": board_cards or ["Qh", "7s", "3d"],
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


def settings_payload():
    return SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=39).model_dump(mode="json")


def analysis_payload(label: str, ev: float, quality_status: str, ev_source: str):
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label=label,
        ev_bb=ev,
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
        explanation=label,
        metadata={"quality_status": quality_status, "ev_source": ev_source},
    ).model_dump(mode="json")


def save_solution(solver_kind: str, solver_version: str, label: str, quality_status: str, ev_source: str, board_cards=None, hero_cards=None):
    response = client.post(
        "/spot-library/save-current",
        json={
            "situation": situation_data(board_cards=board_cards, hero_cards=hero_cards),
            "settings": settings_payload(),
            "analysis": analysis_payload(label, 2.0, quality_status, ev_source),
            "solver_kind": solver_kind,
            "solver_version": solver_version,
            "config_name": f"phase39 {label}",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_real_answer_prefers_validated_ev_backed_real_solution():
    save_solution("fake_external_solver", "phase39-demo", "Demo Bet", "validated", "test")
    save_solution("texas_solver", "phase39-warning", "Warning Real Bet", "warning", "not_available")
    saved_validated = save_solution("texas_solver", "phase39-validated", "Validated Real Bet", "validated", "texas_solver_action_evs")

    response = client.post(
        "/real-answer",
        json={
            "situation": situation_data(),
            "settings": settings_payload(),
            "solver_kind": "fake_external_solver",
            "solver_version": "phase39-request-demo",
            "config_name": "phase39 request",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["solution_id"] == saved_validated["solution"]["solution_id"]
    assert body["solver_kind"] == "texas_solver"
    assert body["quality_status"] == "validated"
    assert body["ev_source"] == "texas_solver_action_evs"
    assert body["recommendation"]["recommended_action"]["label"] == "Validated Real Bet"


def test_similar_match_prefers_validated_ev_backed_solution_over_closer_warning():
    warning = save_solution(
        "texas_solver",
        "phase39-similar-warning",
        "Closer Warning Bet",
        "warning",
        "not_available",
        board_cards=["Qh", "7s", "2d"],
        hero_cards=["As", "Qs"],
    )
    validated = save_solution(
        "texas_solver",
        "phase39-similar-validated",
        "Validated Similar Bet",
        "validated",
        "texas_solver_action_evs",
        board_cards=["Kh", "8s", "2d"],
        hero_cards=["Ad", "Kd"],
    )

    response = client.post(
        "/real-answer",
        json={
            "situation": situation_data(board_cards=["Qh", "7s", "4d"], hero_cards=["As", "Qs"]),
            "settings": settings_payload(),
            "solver_kind": "fake_external_solver",
            "solver_version": "phase39-similar-request",
            "config_name": "phase39 similar request",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": True,
            "queue_if_similar": False,
            "min_similarity": 0.5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "similar"
    assert body["source"] == "similar_library"
    assert body["matched_solution_id"] == validated["solution"]["solution_id"]
    assert body["matched_solution_id"] != warning["solution"]["solution_id"]
    assert body["quality_status"] == "validated"
    assert body["ev_source"] == "texas_solver_action_evs"


def test_knowledge_base_inventory_marks_demo_build_as_non_primary():
    config = client.post(
        "/spot-library/configs",
        json={
            "settings": settings_payload(),
            "name": "phase39 inventory demo config",
            "solver_kind": "fake_external_solver",
            "solver_version": "phase39-inventory-demo",
        },
    )
    assert config.status_code == 200
    created = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": config.json()["config_id"],
            "name": "Phase 39 inventory demo build",
        },
    )
    assert created.status_code == 200
    build_id = created.json()["build"]["build_id"]

    response = client.get("/knowledge-base/inventory")

    assert response.status_code == 200
    body = response.json()
    build = next(item for item in body["builds"] if item["build_id"] == build_id)
    assert build["usage_status"] == "demo"
    assert build["recommendation"]
    assert body["solution_counts"]["total"] >= 0
    assert any(build_id in warning for warning in body["warnings"])
