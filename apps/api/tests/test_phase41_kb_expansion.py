from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def create_config(solver_kind="fake_external_solver", name="phase41"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=41).model_dump(mode="json"),
            "name": name,
            "solver_kind": solver_kind,
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_expansion_scope_is_available_and_preview_reports_guard_counts():
    config = create_config(name="phase41 preview")

    response = client.post(
        "/knowledge-base/expansion-preview",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_expansion_v1",
            "config_id": config["config_id"],
            "name": "Phase 41 expansion preview",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["scope_id"] == "kb_btn_bb_srp_flop_30bb_expansion_v1"
    assert body["total_spots"] > 24
    assert body["unique_spot_count"] <= body["total_spots"]
    assert body["new_spot_count"] >= 1
    assert body["board_texture_distribution"]
    assert body["hero_bucket_distribution"]
    assert body["recommendation"] in {"create_candidate_build", "already_covered", "review_duplicates", "review_failed_before_expanding"}


def test_real_expansion_build_starts_as_candidate_not_active():
    config = create_config(solver_kind="texas_solver", name="phase41 real candidate")

    created = client.post(
        "/knowledge-base/builds",
            json={
                "scope_id": "kb_btn_bb_srp_flop_30bb_expansion_v1",
                "config_id": config["config_id"],
                "name": "Phase 41 real candidate",
                "allow_broken_primary": True,
            },
        )
    assert created.status_code == 200
    build_id = created.json()["build"]["build_id"]

    inventory = client.get("/knowledge-base/inventory")
    assert inventory.status_code == 200
    build = next(item for item in inventory.json()["builds"] if item["build_id"] == build_id)
    assert build["usage_status"] == "candidate"
    assert build_id not in inventory.json()["active_build_ids"]

    readiness = client.get(f"/knowledge-base/builds/{build_id}/readiness")
    assert readiness.status_code == 200
    assert readiness.json()["recommendation"] == "continue"
    assert readiness.json()["can_continue"] is True
    assert readiness.json()["can_activate"] is False
    assert readiness.json()["next_action"] == "run_next_chunk"
    assert readiness.json()["remaining_count"] > 0


def test_smoke_run_updates_readiness_for_demo_expansion_build():
    config = create_config(name="phase41 smoke")
    created = client.post(
        "/knowledge-base/builds",
            json={
                "scope_id": "kb_btn_bb_srp_flop_30bb_expansion_v1",
                "config_id": config["config_id"],
                "name": "Phase 41 demo smoke",
                "allow_broken_primary": True,
            },
        )
    assert created.status_code == 200
    build_id = created.json()["build"]["build_id"]

    ran = client.post(f"/knowledge-base/builds/{build_id}/run", json={"max_items": 3, "stop_on_error": True})
    assert ran.status_code == 200
    assert ran.json()["build"]["solved_count"] >= 1

    readiness = client.get(f"/knowledge-base/builds/{build_id}/readiness")
    assert readiness.status_code == 200
    body = readiness.json()
    assert body["planned_count"] > 24
    assert body["solved_count"] >= 1
    assert "can_continue" in body
    assert "blocking_reasons" in body
    assert body["recommendation"] in {"continue", "pause_and_debug", "ready_for_activation"}


def validated_analysis_payload(label="Validated Bet"):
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


def test_readiness_can_activate_when_solved_plus_skipped_cover_planned():
    config = create_config(solver_kind="texas_solver", name="phase41 activation readiness")
    created = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": config["config_id"],
            "name": "Phase 41 activation readiness",
        },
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
                "analysis": validated_analysis_payload(),
                "solver_kind": "texas_solver",
                "solver_version": "phase41 activation readiness",
                "config_name": "phase41 activation readiness",
            },
        )
        assert saved.status_code == 200

    rebuilt = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": build["config_id"],
            "name": "Phase 41 activation readiness skipped",
        },
    )
    assert rebuilt.status_code == 200
    readiness = client.get(f"/knowledge-base/builds/{rebuilt.json()['build']['build_id']}/readiness")

    assert readiness.status_code == 200
    body = readiness.json()
    assert body["recommendation"] == "ready_for_activation"
    assert body["can_activate"] is True
    assert body["completed_count"] == body["planned_count"]
    assert body["validated_count"] == body["planned_count"]
    assert body["ev_backed_count"] == body["planned_count"]
