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


def _config(name: str, solver_kind: str = "texas_solver"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=47).model_dump(mode="json"),
            "name": name,
            "solver_kind": solver_kind,
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _analysis(label: str, ev_source: str = "texas_solver_action_evs"):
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
        metadata={"quality_status": "validated", "ev_source": ev_source},
    ).model_dump(mode="json")


def _save_all_build_items(build: dict, config: dict, label: str):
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
                "analysis": _analysis(label),
                "solver_kind": "texas_solver",
                "solver_version": config["solver_version"],
                "config_name": label,
            },
        )
        assert saved.status_code == 200


def _ready_build(scope_id: str, config: dict, name: str):
    created = client.post("/knowledge-base/builds", json={"scope_id": scope_id, "config_id": config["config_id"], "name": name})
    assert created.status_code == 200
    _save_all_build_items(created.json()["build"], config, name)
    rebuilt = client.post("/knowledge-base/builds", json={"scope_id": scope_id, "config_id": config["config_id"], "name": f"{name} rebuilt"})
    assert rebuilt.status_code == 200
    return rebuilt.json()


def test_40bb_candidate_smoke_passes_when_items_are_ev_backed_and_does_not_become_primary():
    _clear_primary_flags()
    config = _config("phase47 smoke pass")
    starter = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 47 starter")
    activated = client.post(f"/knowledge-base/builds/{starter['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    candidate = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 47 40bb candidate")
    smoke = client.post(
        f"/knowledge-base/builds/{candidate['build']['build_id']}/run",
        json={"max_items": 3, "retry_failed": False, "stop_on_error": True},
    )
    assert smoke.status_code == 200
    assert smoke.json()["build"]["is_primary"] == 0

    readiness = client.get(f"/knowledge-base/builds/{candidate['build']['build_id']}/readiness")
    assert readiness.status_code == 200
    body = readiness.json()
    assert body["failed_count"] == 0
    assert body["warning_count"] == 0
    assert body["ev_backed_count"] == body["completed_count"]
    assert body["recommendation"] == "ready_for_activation"

    events = client.get("/knowledge-base/events", params={"limit": 10}).json()
    assert any(event["event_type"] == "expansion_smoke_passed" and event["build_id"] == candidate["build"]["build_id"] for event in events)


def test_smoke_failure_records_failed_event_for_missing_ev_candidate():
    if client.get("/knowledge-base/primary-audit").json()["status"] == "broken":
        config = _config("phase47 smoke fail primary")
        starter = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 47 fail primary")
        activated = client.post(f"/knowledge-base/builds/{starter['build']['build_id']}/activate", json={})
        assert activated.status_code == 200
    fake_config = _config("phase47 smoke fail", "fake_external_solver")
    created = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_40bb_v1",
            "config_id": fake_config["config_id"],
            "name": "Phase 47 fake 40bb smoke",
        },
    )
    assert created.status_code == 200
    build_id = created.json()["build"]["build_id"]

    smoke = client.post(
        f"/knowledge-base/builds/{build_id}/run",
        json={"max_items": 3, "retry_failed": False, "stop_on_error": True},
    )
    assert smoke.status_code == 200

    events = client.get("/knowledge-base/events", params={"limit": 10}).json()
    assert any(event["event_type"] == "expansion_smoke_failed" and event["build_id"] == build_id for event in events)


def test_controlled_chunk_events_and_completion_are_recorded_for_ready_candidate():
    _clear_primary_flags()
    config = _config("phase48 chunk events")
    starter = _ready_build("kb_btn_bb_srp_flop_30bb_v1", config, "Phase 48 starter")
    activated = client.post(f"/knowledge-base/builds/{starter['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    candidate = _ready_build("kb_btn_bb_srp_flop_40bb_v1", config, "Phase 48 40bb candidate")
    run = client.post(
        f"/knowledge-base/builds/{candidate['build']['build_id']}/run",
        json={"max_items": 5, "retry_failed": False, "stop_on_error": True},
    )
    assert run.status_code == 200
    assert run.json()["build"]["is_primary"] == 0

    readiness = client.get(f"/knowledge-base/builds/{candidate['build']['build_id']}/readiness").json()
    assert readiness["recommendation"] == "ready_for_activation"
    assert readiness["can_activate"] is True
    assert readiness["ev_backed_count"] == readiness["planned_count"]

    events = client.get("/knowledge-base/events", params={"limit": 20}).json()
    event_types = [event["event_type"] for event in events if event["build_id"] == candidate["build"]["build_id"]]
    assert "expansion_chunk_started" in event_types
    assert "expansion_chunk_passed" in event_types
    assert "expansion_completed" in event_types
