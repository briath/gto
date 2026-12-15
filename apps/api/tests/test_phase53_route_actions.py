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
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=53).model_dump(mode="json"),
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


def _action_payload(detail: dict, config: dict, action: str):
    return {
        "action": action,
        "situation": detail["situation"],
        "settings": detail["settings"],
        "solver_kind": "texas_solver",
        "solver_version": config["solver_version"],
        "config_name": "phase53 action",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": action == "use_similar_with_warning",
        "queue_if_similar": False,
        "min_similarity": 0.65,
    }


def _different_hero_cards(situation: dict):
    return [card for card in ["As", "Ks", "Qh", "Jh", "Ts", "9s"] if card not in situation["board_cards"]][:2]


def test_route_action_get_real_answer_for_primary_and_active_branch():
    _clear_primary_flags()
    config = _config("phase53 exact")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 53 primary")
    assert client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={}).status_code == 200
    active = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 53 active")

    primary_item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    primary_detail = client.get(f"/spot-library/spots/{primary_item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()
    primary_action = client.post("/knowledge-base/spot-route-action", json=_action_payload(primary_detail, config, "get_real_answer"))
    assert primary_action.status_code == 200
    primary_body = primary_action.json()
    assert primary_body["status"] == "done"
    assert primary_body["answer"]["source"] == "library"
    assert primary_body["answer"]["branch_usage_status"] == "primary"

    active_item = client.get(f"/spot-packs/{active['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    active_detail = client.get(f"/spot-library/spots/{active_item['spot_id']}/detail", params={"config_id": active["build"]["config_id"]}).json()
    active_action = client.post("/knowledge-base/spot-route-action", json=_action_payload(active_detail, config, "get_real_answer"))
    assert active_action.status_code == 200
    active_body = active_action.json()
    assert active_body["status"] == "done"
    assert active_body["answer"]["branch_usage_status"] == "active_branch"


def test_route_action_queue_similar_candidate_and_blocked_unsupported():
    _clear_primary_flags()
    config = _config("phase53 actions")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 53 action source")
    assert client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={}).status_code == 200
    item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()

    unsolved = deepcopy(detail)
    unsolved["situation"]["hero_cards"] = _different_hero_cards(unsolved["situation"])
    queued = client.post("/knowledge-base/spot-route-action", json=_action_payload(unsolved, config, "queue_exact_solve")).json()
    assert queued["status"] == "queued"
    assert queued["job"]["id"]

    similar = deepcopy(detail)
    for player in similar["situation"]["players"]:
        player["stack"] = 20.0
    similar_action = client.post("/knowledge-base/spot-route-action", json=_action_payload(similar, config, "use_similar_with_warning")).json()
    assert similar_action["status"] == "done"
    assert similar_action["answer"]["source"] == "similar_library"

    missing = deepcopy(detail)
    missing["situation"]["players"][0]["position"] = "CO"
    missing["situation"]["players"][1]["position"] = "SB"
    candidate = client.post("/knowledge-base/spot-route-action", json=_action_payload(missing, config, "create_branch_candidate")).json()
    assert candidate["status"] == "done"
    assert candidate["candidate_branch"]["position_family"] == "CO_vs_SB"

    unsupported = deepcopy(detail)
    unsupported["situation"]["players"].append({"seat": 9, "stack": 30.0, "is_active": True, "name": "CO", "position": "CO"})
    blocked = client.post("/knowledge-base/spot-route-action", json=_action_payload(unsupported, config, "get_real_answer")).json()
    assert blocked["status"] == "blocked"
    assert blocked["decision"]["route"] == "unsupported"
