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
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=49).model_dump(mode="json"),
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


def test_40bb_ready_build_is_kept_as_active_branch_and_exact_real_answer_routes_to_it():
    _clear_primary_flags()
    config = _config("phase49 branch")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 49 30bb primary")
    activated = client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    branch = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 49 40bb branch")
    decision = client.get(f"/knowledge-base/builds/{branch['build']['build_id']}/activation-decision")
    assert decision.status_code == 200
    decision_body = decision.json()
    assert decision_body["decision"] == "keep_as_active_branch"
    assert decision_body["can_activate"] is True
    assert decision_body["should_replace_primary"] is False

    branches = client.get("/knowledge-base/branches")
    assert branches.status_code == 200
    branch_rows = branches.json()["branches"]
    primary_branch = next(item for item in branch_rows if item["build_id"] == primary["build"]["build_id"])
    active_branch = next(item for item in branch_rows if item["build_id"] == branch["build"]["build_id"])
    assert primary_branch["usage_status"] == "primary"
    assert active_branch["usage_status"] == "active_branch"
    assert primary_branch["branch_key"] != active_branch["branch_key"]

    blocked = client.post(f"/knowledge-base/builds/{branch['build']['build_id']}/activate", json={})
    assert blocked.status_code == 400

    primary_item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    primary_detail = client.get(f"/spot-library/spots/{primary_item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()
    primary_answer = client.post(
        "/real-answer",
        json={
            "situation": primary_detail["situation"],
            "settings": primary_detail["settings"],
            "solver_kind": "texas_solver",
            "solver_version": config["solver_version"],
            "config_name": "phase49 route primary",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )
    assert primary_answer.status_code == 200
    assert primary_answer.json()["spot_id"] == primary_item["spot_id"]
    assert primary_answer.json()["source"] == "library"
    assert primary_answer.json()["branch_build_id"] == primary["build"]["build_id"]
    assert primary_answer.json()["branch_usage_status"] == "primary"

    branch_item = client.get(f"/spot-packs/{branch['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    branch_detail = client.get(f"/spot-library/spots/{branch_item['spot_id']}/detail", params={"config_id": branch["build"]["config_id"]}).json()
    branch_answer = client.post(
        "/real-answer",
        json={
            "situation": branch_detail["situation"],
            "settings": branch_detail["settings"],
            "solver_kind": "texas_solver",
            "solver_version": config["solver_version"],
            "config_name": "phase49 route branch",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )
    assert branch_answer.status_code == 200
    assert branch_answer.json()["spot_id"] == branch_item["spot_id"]
    assert branch_answer.json()["source"] == "library"
    assert branch_answer.json()["branch_build_id"] == branch["build"]["build_id"]
    assert branch_answer.json()["branch_usage_status"] == "active_branch"

    forced = client.post(
        f"/knowledge-base/builds/{branch['build']['build_id']}/activate",
        json={"force_cross_branch_activation": True, "deactivate_previous": True, "archive_previous": False},
    )
    assert forced.status_code == 200
    assert forced.json()["primary_build_id"] == branch["build"]["build_id"]


def test_same_scope_equivalent_ready_build_can_activate_without_cross_branch_override():
    _clear_primary_flags()
    config = _config("phase49 same scope")
    first = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 49 first")
    second = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 49 second")
    activated = client.post(f"/knowledge-base/builds/{first['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    decision = client.get(f"/knowledge-base/builds/{second['build']['build_id']}/activation-decision").json()
    assert decision["decision"] == "activate_as_primary"

    replacement = client.post(f"/knowledge-base/builds/{second['build']['build_id']}/activate", json={})
    assert replacement.status_code == 200
    assert replacement.json()["primary_build_id"] == second["build"]["build_id"]
