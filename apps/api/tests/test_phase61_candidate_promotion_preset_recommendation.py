from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=61).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(position_family: str = "BTN_vs_BB", street: str = "flop", status: str = "draft"):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": position_family,
                "street": street,
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": f"{position_family} {street} 20bb",
            },
            "priority": 61,
            "status": status,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_new_candidate_recommends_smoke_and_blocks_broad():
    config = _config("phase61 draft")
    candidate = _candidate()

    response = client.get(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preset-recommendation",
        params={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["recommended_preset_id"] == "smoke"
    assert "smoke" in body["allowed_preset_ids"]
    assert "broad" in body["blocked_preset_ids"]
    assert body["estimated_spots_by_preset"]["smoke"] > 0


def test_recommendation_contains_estimates_for_all_presets():
    config = _config("phase61 estimates")
    candidate = _candidate()

    response = client.get(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preset-recommendation",
        params={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert {estimate["preset_id"] for estimate in body["estimates"]} == {"smoke", "small", "standard", "broad"}
    assert set(body["estimated_spots_by_preset"]) == {"smoke", "small", "standard", "broad"}


def test_recommendation_unknown_candidate_returns_404():
    config = _config("phase61 missing")

    response = client.get(
        "/knowledge-base/branch-candidates/missing/promotion-preset-recommendation",
        params={"config_id": config["config_id"]},
    )

    assert response.status_code == 404


def test_unsupported_candidate_blocks_all_presets_with_warning():
    config = _config("phase61 unsupported")
    candidate = _candidate(position_family="UTG_vs_MP")

    response = client.get(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preset-recommendation",
        params={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["recommended_preset_id"] is None
    assert body["allowed_preset_ids"] == []
    assert set(body["blocked_preset_ids"]) == {"smoke", "small", "standard", "broad"}
    assert any("Unsupported position family" in warning for warning in body["warnings"])


def test_rejected_candidate_blocks_all_presets():
    config = _config("phase61 rejected")
    candidate = _candidate(status="rejected")

    response = client.get(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preset-recommendation",
        params={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["recommended_preset_id"] is None
    assert body["allowed_preset_ids"] == []
    assert set(body["blocked_preset_ids"]) == {"smoke", "small", "standard", "broad"}
