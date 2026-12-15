from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def settings_payload():
    return SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=43).model_dump(mode="json")


def create_config(name: str, version: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": settings_payload(),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": version,
        },
    )
    assert response.status_code == 200
    return response.json()


def analysis_payload(label: str):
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


def create_ready_build(config, name: str):
    created = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "kb_btn_bb_srp_flop_30bb_v1", "config_id": config["config_id"], "name": name},
    )
    assert created.status_code == 200
    build = created.json()["build"]
    items = client.get(f"/spot-packs/{build['pack_id']}/items", params={"limit": 100}).json()
    for item in items:
        detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": build["config_id"]})
        assert detail.status_code == 200
        body = detail.json()
        saved = client.post(
            "/spot-library/save-current",
            json={
                "situation": body["situation"],
                "settings": body["settings"],
                "analysis": analysis_payload(f"{name} primary"),
                "solver_kind": "texas_solver",
                "solver_version": config["solver_version"],
                "config_name": name,
            },
        )
        assert saved.status_code == 200
    rebuilt = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "kb_btn_bb_srp_flop_30bb_v1", "config_id": config["config_id"], "name": f"{name} skipped"},
    )
    assert rebuilt.status_code == 200
    return rebuilt.json()


def test_activate_ready_build_sets_single_primary():
    first = create_ready_build(create_config("phase43 first", "phase43-first"), "Phase 43 first")
    second = create_ready_build(create_config("phase43 second", "phase43-second"), "Phase 43 second")

    activated_first = client.post(f"/knowledge-base/builds/{first['build']['build_id']}/activate", json={})
    assert activated_first.status_code == 200
    assert activated_first.json()["primary_build_id"] == first["build"]["build_id"]

    activated_second = client.post(f"/knowledge-base/builds/{second['build']['build_id']}/activate", json={})
    assert activated_second.status_code == 200
    body = activated_second.json()
    assert body["primary_build_id"] == second["build"]["build_id"]
    primaries = [item for item in body["builds"] if item["is_primary"]]
    assert [item["build_id"] for item in primaries] == [second["build"]["build_id"]]
    assert body["previous_primary_build_ids"] == [first["build"]["build_id"]]


def test_activate_rejects_archived_and_not_ready_builds():
    config = create_config("phase43 reject", "phase43-reject")
    created = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "kb_btn_bb_srp_flop_30bb_v1", "config_id": config["config_id"], "name": "Phase 43 reject"},
    )
    assert created.status_code == 200
    build_id = created.json()["build"]["build_id"]

    not_ready = client.post(f"/knowledge-base/builds/{build_id}/activate", json={})
    assert not_ready.status_code == 400

    archived = client.post(f"/knowledge-base/builds/{build_id}/archive", json={})
    assert archived.status_code == 200
    archived_activate = client.post(f"/knowledge-base/builds/{build_id}/activate", json={})
    assert archived_activate.status_code == 400


def test_real_answer_prefers_primary_build_membership_over_requested_nonprimary_config():
    primary_config = create_config("phase43 primary priority", "phase43-primary-priority")
    primary_build = create_ready_build(primary_config, "Phase 43 primary priority")
    activated = client.post(f"/knowledge-base/builds/{primary_build['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    item = client.get(f"/spot-packs/{primary_build['build']['pack_id']}/items", params={"limit": 1}).json()[0]
    primary_detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": primary_build["build"]["config_id"]}).json()
    nonprimary_config = create_config("phase43 nonprimary priority", "phase43-nonprimary-priority")
    saved_nonprimary = client.post(
        "/spot-library/save-current",
        json={
            "situation": primary_detail["situation"],
            "settings": primary_detail["settings"],
            "analysis": analysis_payload("Nonprimary Bet"),
            "solver_kind": "texas_solver",
            "solver_version": nonprimary_config["solver_version"],
            "config_name": "phase43 nonprimary priority",
        },
    )
    assert saved_nonprimary.status_code == 200

    answer = client.post(
        "/real-answer",
        json={
            "situation": primary_detail["situation"],
            "settings": primary_detail["settings"],
            "solver_kind": "texas_solver",
            "solver_version": nonprimary_config["solver_version"],
            "config_name": "phase43 request nonprimary",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )

    assert answer.status_code == 200
    body = answer.json()
    assert body["source"] == "library"
    assert body["config_id"] == primary_build["build"]["config_id"]
    assert body["recommendation"]["recommended_action"]["label"] != "Nonprimary Bet"
