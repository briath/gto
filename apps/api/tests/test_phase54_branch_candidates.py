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
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=54).model_dump(mode="json"),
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
        "config_name": "phase54 action",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": False,
        "queue_if_similar": False,
        "min_similarity": 0.65,
    }


def test_branch_candidate_endpoints_create_dedupe_list_get_and_patch():
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": "CO_vs_SB",
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": "CO vs SB Flop 20bb",
            },
            "source_spot_id": "spot_manual_phase54",
            "reason": "Manual candidate",
            "priority": 70,
        },
    )
    assert response.status_code == 200
    first = response.json()
    assert first["created"] is True
    candidate_id = first["candidate"]["candidate_id"]

    duplicate = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": "CO_vs_SB",
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": "CO vs SB Flop 20bb",
            }
        },
    ).json()
    assert duplicate["created"] is False
    assert duplicate["candidate"]["candidate_id"] == candidate_id

    listed = client.get("/knowledge-base/branch-candidates")
    assert listed.status_code == 200
    assert any(item["candidate_id"] == candidate_id for item in listed.json()["candidates"])

    fetched = client.get(f"/knowledge-base/branch-candidates/{candidate_id}")
    assert fetched.status_code == 200
    assert fetched.json()["priority"] == 70

    patched = client.patch(f"/knowledge-base/branch-candidates/{candidate_id}", json={"status": "draft", "priority": 30})
    assert patched.status_code == 200
    assert patched.json()["status"] == "draft"
    assert patched.json()["priority"] == 30


def test_route_action_create_branch_candidate_saves_backlog_and_unsupported_is_blocked():
    _clear_primary_flags()
    config = _config("phase54 route")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 54 primary")
    assert client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={}).status_code == 200
    item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()

    missing = deepcopy(detail)
    missing["situation"]["players"][0]["position"] = "CO"
    missing["situation"]["players"][1]["position"] = "SB"
    saved = client.post("/knowledge-base/spot-route-action", json=_action_payload(missing, config, "create_branch_candidate"))
    assert saved.status_code == 200
    body = saved.json()
    assert body["status"] == "done"
    assert body["saved_candidate"]["position_family"] == "CO_vs_SB"
    assert body["saved_candidate"]["status"] == "planned"

    repeated = client.post("/knowledge-base/spot-route-action", json=_action_payload(missing, config, "create_branch_candidate")).json()
    assert repeated["saved_candidate"]["candidate_id"] == body["saved_candidate"]["candidate_id"]

    unsupported = deepcopy(detail)
    unsupported["situation"]["players"].append({"seat": 9, "stack": 30.0, "is_active": True, "name": "CO", "position": "CO"})
    blocked = client.post("/knowledge-base/spot-route-action", json=_action_payload(unsupported, config, "create_branch_candidate"))
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
