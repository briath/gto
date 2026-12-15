from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=55).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(position_family="BTN_vs_BB", action_line="check_to_ip_single_raised_pot", status="planned"):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": position_family,
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": action_line,
                "recommended_scope_name": f"{position_family} Flop 20bb",
            },
            "status": status,
            "priority": 55,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_candidate_promotion_preview_builds_spot_pack_request():
    config = _config("phase55 preview")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["candidate"]["candidate_id"] == candidate["candidate_id"]
    assert body["can_promote"] is True
    assert body["spot_pack_request"]["position_family"] == "BTN_vs_BB"
    assert body["spot_pack_request"]["stack_bb"] == 20.0
    assert body["preview"]["quality"]["total_spots"] > 0


def test_candidate_promotion_preview_validation_warnings_and_404s():
    config = _config("phase55 validation")
    rejected = _candidate(position_family="SB_vs_BB", status="rejected")
    rejected_preview = client.post(
        f"/knowledge-base/branch-candidates/{rejected['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"]},
    )
    assert rejected_preview.status_code == 200
    assert rejected_preview.json()["can_promote"] is False
    assert any("rejected" in warning for warning in rejected_preview.json()["warnings"])

    unknown_action = _candidate(position_family="CO_vs_BTN", action_line="strange_line")
    unknown_preview = client.post(
        f"/knowledge-base/branch-candidates/{unknown_action['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"]},
    )
    assert unknown_preview.status_code == 200
    assert any("Unknown action line" in warning for warning in unknown_preview.json()["warnings"])

    missing_candidate = client.post("/knowledge-base/branch-candidates/missing/promotion-preview", json={"config_id": config["config_id"]})
    assert missing_candidate.status_code == 404

    missing_config = client.post(
        f"/knowledge-base/branch-candidates/{unknown_action['candidate_id']}/promotion-preview",
        json={"config_id": "missing_config"},
    )
    assert missing_config.status_code == 404
