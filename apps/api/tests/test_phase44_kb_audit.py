from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def _settings_payload():
    return SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=44).model_dump(mode="json")


def _create_config():
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": _settings_payload(),
            "name": "phase44 audit",
            "solver_kind": "texas_solver",
            "solver_version": "phase44-audit",
        },
    )
    assert response.status_code == 200
    return response.json()


def _analysis_payload(label: str):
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


def _create_ready_build(scope_id: str, config: dict, name: str):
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
                "analysis": _analysis_payload(f"{name} validated"),
                "solver_kind": "texas_solver",
                "solver_version": config["solver_version"],
                "config_name": name,
            },
        )
        assert saved.status_code == 200
    rebuilt = client.post("/knowledge-base/builds", json={"scope_id": scope_id, "config_id": config["config_id"], "name": f"{name} rebuilt"})
    assert rebuilt.status_code == 200
    return rebuilt.json()


def test_primary_audit_compares_new_primary_to_previous_primary():
    config = _create_config()
    starter = _create_ready_build(config=config, scope_id="kb_btn_bb_srp_flop_30bb_v1", name="Phase 44 starter")
    first_activation = client.post(f"/knowledge-base/builds/{starter['build']['build_id']}/activate", json={})
    assert first_activation.status_code == 200
    expansion = _create_ready_build(config=config, scope_id="kb_btn_bb_srp_flop_30bb_expansion_v1", name="Phase 44 expansion")

    second_activation = client.post(f"/knowledge-base/builds/{expansion['build']['build_id']}/activate", json={})
    assert second_activation.status_code == 200

    comparison = client.get(
        f"/knowledge-base/builds/{expansion['build']['build_id']}/compare",
        params={"other_build_id": starter["build"]["build_id"]},
    )
    assert comparison.status_code == 200
    compare_body = comparison.json()
    assert compare_body["recommendation"] == "primary_superset"
    assert compare_body["shared_spot_count"] == starter["build"]["planned_count"]
    assert compare_body["build_only_spot_count"] > 0
    assert compare_body["other_only_spot_count"] == 0
    assert compare_body["build_ev_backed_count"] == expansion["build"]["planned_count"]

    audit = client.get("/knowledge-base/primary-audit")
    assert audit.status_code == 200
    body = audit.json()
    assert body["status"] == "healthy"
    assert body["primary_build_id"] == expansion["build"]["build_id"]
    assert body["previous_primary_build_ids"] == [starter["build"]["build_id"]]
    assert body["compare_to_previous"]["recommendation"] == "primary_superset"
    assert body["sample_real_answer_results"]
    assert all(sample["source"] == "library" for sample in body["sample_real_answer_results"])

    reverse_comparison = client.get(
        f"/knowledge-base/builds/{starter['build']['build_id']}/compare",
        params={"other_build_id": expansion["build"]["build_id"]},
    )
    assert reverse_comparison.status_code == 200
    reverse_body = reverse_comparison.json()
    assert reverse_body["recommendation"] == "primary_missing_coverage"
    assert reverse_body["other_only_spot_count"] > 0
