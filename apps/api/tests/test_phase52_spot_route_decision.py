from copy import deepcopy

from fastapi.testclient import TestClient

from app.db.repositories import list_knowledge_base_builds, update_knowledge_base_build
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def _clear_primary_flags():
    db = SessionLocal()
    try:
        for build in list_knowledge_base_builds(db):
            update_knowledge_base_build(db, build, is_primary=0, primary_at=None, activated_from_build_id=None)
    finally:
        db.close()


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=52).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _analysis(label: str):
    action = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label=label,
        ev_bb=1.5,
        profitability_percent=12.0,
        frequency_percent=70.0,
        verdict=Verdict.BEST,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=action,
        legal_actions=[],
        action_evaluations=[action],
        metrics={
            "effective_stack": 30.0,
            "hero_stack_bb": 30.0,
            "pot_bb": 6.5,
            "spr": 4.6,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.95,
        explanation=label,
        metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
    ).model_dump(mode="json")


def _ready_build(scope_id: str, config: dict, name: str):
    created = client.post("/knowledge-base/builds", json={"scope_id": scope_id, "config_id": config["config_id"], "name": name})
    assert created.status_code == 200
    build = created.json()["build"]
    items = client.get(f"/spot-packs/{build['pack_id']}/items", params={"limit": 200}).json()
    for item in items:
        detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": build["config_id"]})
        assert detail.status_code == 200
        body = detail.json()
        saved = client.post(
            "/spot-library/save-current",
            json={
                "situation": body["situation"],
                "settings": body["settings"],
                "analysis": _analysis(name),
                "solver_kind": "texas_solver",
                "solver_version": config["solver_version"],
                "config_name": name,
            },
        )
        assert saved.status_code == 200
    rebuilt = client.post("/knowledge-base/builds", json={"scope_id": scope_id, "config_id": config["config_id"], "name": f"{name} rebuilt"})
    assert rebuilt.status_code == 200
    return rebuilt.json()


def _payload(detail: dict, config: dict, *, auto_queue: bool = False):
    return {
        "situation": detail["situation"],
        "settings": detail["settings"],
        "solver_kind": "texas_solver",
        "solver_version": config["solver_version"],
        "config_name": "phase52 route",
        "auto_queue": auto_queue,
        "allow_mock_fallback": False,
        "allow_similar": False,
    }


def test_spot_route_decision_exact_primary_active_and_queue_route():
    _clear_primary_flags()
    config = _config("phase52 exact")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 52 primary")
    assert client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={}).status_code == 200
    active = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 52 active")

    primary_item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    primary_detail = client.get(f"/spot-library/spots/{primary_item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()
    primary_route = client.post("/knowledge-base/spot-route-decision", json=_payload(primary_detail, config)).json()
    assert primary_route["route"] == "use_exact_answer"
    assert primary_route["confidence"] == "high"
    assert primary_route["can_answer_now"] is True

    active_item = client.get(f"/spot-packs/{active['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    active_detail = client.get(f"/spot-library/spots/{active_item['spot_id']}/detail", params={"config_id": active["build"]["config_id"]}).json()
    active_route = client.post("/knowledge-base/spot-route-decision", json=_payload(active_detail, config)).json()
    assert active_route["route"] == "use_active_branch_answer"
    assert active_route["confidence"] == "medium"

    unsolved_exact_shape = deepcopy(primary_detail)
    available_cards = [card for card in ["As", "Ks", "Qh", "Jh", "Ts", "9s"] if card not in unsolved_exact_shape["situation"]["board_cards"]]
    unsolved_exact_shape["situation"]["hero_cards"] = available_cards[:2]
    route_response = client.post("/knowledge-base/spot-route-decision", json=_payload(unsolved_exact_shape, config, auto_queue=True))
    assert route_response.status_code == 200
    queued_route = route_response.json()
    assert queued_route["route"] == "queue_exact_solve"
    assert queued_route["should_queue"] is True
    assert queued_route["job_id"] is not None


def test_spot_route_decision_similar_missing_and_unsupported():
    _clear_primary_flags()
    config = _config("phase52 routes")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 52 route source")
    assert client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={}).status_code == 200
    item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()

    similar = deepcopy(detail)
    for player in similar["situation"]["players"]:
        player["stack"] = 20.0
    similar_route = client.post("/knowledge-base/spot-route-decision", json=_payload(similar, config)).json()
    assert similar_route["route"] == "use_similar_with_warning"
    assert similar_route["can_answer_now"] is True
    assert similar_route["candidate_branch"]["stack_depth"] == "20bb"

    missing = deepcopy(detail)
    missing["situation"]["players"][0]["position"] = "CO"
    missing["situation"]["players"][1]["position"] = "SB"
    missing_route = client.post("/knowledge-base/spot-route-decision", json=_payload(missing, config)).json()
    assert missing_route["route"] == "create_branch_candidate"
    assert missing_route["should_create_branch"] is True

    unsupported = deepcopy(detail)
    unsupported["situation"]["players"].append({"seat": 9, "stack": 30.0, "is_active": True, "name": "CO", "position": "CO"})
    unsupported_route = client.post("/knowledge-base/spot-route-decision", json=_payload(unsupported, config)).json()
    assert unsupported_route["route"] == "unsupported"
    assert unsupported_route["primary_action"] == "show_unsupported"
