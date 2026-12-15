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
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=51).model_dump(mode="json"),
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


def _preview_payload(detail: dict, config: dict):
    return {
        "situation": detail["situation"],
        "settings": detail["settings"],
        "solver_kind": "texas_solver",
        "solver_version": config["solver_version"],
        "config_name": "phase51 preview",
        "auto_queue": False,
        "allow_mock_fallback": False,
        "allow_similar": False,
    }


def test_branch_match_preview_explains_exact_primary_and_active_branch():
    _clear_primary_flags()
    config = _config("phase51 exact")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 51 primary")
    activated = client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={})
    assert activated.status_code == 200
    active = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 51 active branch")

    primary_item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    primary_detail = client.get(f"/spot-library/spots/{primary_item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()
    primary_preview = client.post("/knowledge-base/branch-match-preview", json=_preview_payload(primary_detail, config))
    assert primary_preview.status_code == 200
    primary_body = primary_preview.json()
    assert primary_body["status"] == "exact_match"
    assert primary_body["recommended_next_action"] == "use_real_answer"
    assert primary_body["matched_branch"]["usage_status"] == "primary"
    assert primary_body["matched_branch"]["build_id"] == primary["build"]["build_id"]

    active_item = client.get(f"/spot-packs/{active['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    active_detail = client.get(f"/spot-library/spots/{active_item['spot_id']}/detail", params={"config_id": active["build"]["config_id"]}).json()
    active_preview = client.post("/knowledge-base/branch-match-preview", json=_preview_payload(active_detail, config))
    assert active_preview.status_code == 200
    active_body = active_preview.json()
    assert active_body["status"] == "exact_match"
    assert active_body["matched_branch"]["usage_status"] == "active_branch"
    assert active_body["matched_branch"]["build_id"] == active["build"]["build_id"]


def test_branch_match_preview_suggests_similar_branch_for_unsolved_stack_and_blocks_unsupported():
    _clear_primary_flags()
    config = _config("phase51 similar")
    primary = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 51 similar source")
    activated = client.post(f"/knowledge-base/builds/{primary['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    item = client.get(f"/spot-packs/{primary['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": primary["build"]["config_id"]}).json()
    changed = deepcopy(detail)
    for player in changed["situation"]["players"]:
        player["stack"] = 20.0
    similar_preview = client.post("/knowledge-base/branch-match-preview", json=_preview_payload(changed, config))
    assert similar_preview.status_code == 200
    similar_body = similar_preview.json()
    assert similar_body["status"] == "similar_branch_available"
    assert similar_body["recommended_next_action"] == "use_similar_with_warning"
    assert any(branch["build_id"] == primary["build"]["build_id"] for branch in similar_body["candidate_branches"])

    unsupported = deepcopy(detail)
    unsupported["situation"]["players"].append({"seat": 9, "stack": 30.0, "is_active": True, "name": "CO", "position": "CO"})
    unsupported_preview = client.post("/knowledge-base/branch-match-preview", json=_preview_payload(unsupported, config))
    assert unsupported_preview.status_code == 200
    unsupported_body = unsupported_preview.json()
    assert unsupported_body["status"] == "unsupported_spot"
    assert unsupported_body["recommended_next_action"] == "unsupported"
