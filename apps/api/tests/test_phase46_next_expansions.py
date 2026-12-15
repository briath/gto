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


def _config():
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=46).model_dump(mode="json"),
            "name": "phase46 next expansions",
            "solver_kind": "texas_solver",
            "solver_version": "phase46-next",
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


def _ready_starter_build(config: dict):
    created = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "kb_btn_bb_srp_flop_30bb_v1", "config_id": config["config_id"], "name": "Phase 46 starter"},
    )
    assert created.status_code == 200
    build = created.json()["build"]
    items = client.get(f"/spot-packs/{build['pack_id']}/items", params={"limit": 100}).json()
    for item in items:
        detail = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": build["config_id"]})
        body = detail.json()
        saved = client.post(
            "/spot-library/save-current",
            json={
                "situation": body["situation"],
                "settings": body["settings"],
                "analysis": _analysis("Phase 46 validated"),
                "solver_kind": "texas_solver",
                "solver_version": config["solver_version"],
                "config_name": "phase46 next expansions",
            },
        )
        assert saved.status_code == 200
    rebuilt = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "kb_btn_bb_srp_flop_30bb_v1", "config_id": config["config_id"], "name": "Phase 46 starter rebuilt"},
    )
    assert rebuilt.status_code == 200
    return rebuilt.json()


def test_next_expansions_block_when_primary_audit_is_broken():
    _clear_primary_flags()

    response = client.get("/knowledge-base/next-expansions")

    assert response.status_code == 200
    body = response.json()
    assert body["gate_status"] == "blocked"
    assert body["recommendations"] == []


def test_next_expansions_rank_supported_scope_candidates_for_healthy_primary():
    _clear_primary_flags()
    config = _config()
    starter = _ready_starter_build(config)
    activated = client.post(f"/knowledge-base/builds/{starter['build']['build_id']}/activate", json={})
    assert activated.status_code == 200

    gaps = client.get("/knowledge-base/coverage-gaps")
    assert gaps.status_code == 200
    gaps_body = gaps.json()
    assert gaps_body["gate_status"] == "allowed"
    assert "kb_btn_bb_srp_flop_30bb_v1" in gaps_body["covered_scope_ids"]
    assert "kb_btn_bb_srp_flop_40bb_v1" in gaps_body["missing_scope_ids"]

    response = client.get("/knowledge-base/next-expansions", params={"config_id": config["config_id"]})
    assert response.status_code == 200
    body = response.json()
    assert body["gate_status"] == "allowed"
    assert body["recommendations"]
    priorities = [item["priority"] for item in body["recommendations"]]
    assert priorities == sorted(priorities, reverse=True)
    assert body["recommendations"][0]["estimated_new_spots"] > 0
    assert body["recommendations"][0]["risk"] in {"low", "medium", "high"}
