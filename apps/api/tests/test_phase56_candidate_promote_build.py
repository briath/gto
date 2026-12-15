from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=56).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(status="planned", position_family="BTN_vs_BB"):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": position_family,
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": f"{position_family} Flop 20bb",
            },
            "status": status,
            "priority": 56,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_candidate_promote_creates_build_and_is_idempotent():
    config = _config("phase56 promote")
    candidate = _candidate()

    promoted = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"], "name": "Phase 56 promoted build", "auto_run": False},
    )

    assert promoted.status_code == 200
    body = promoted.json()
    assert body["created"] is True
    assert body["candidate"]["status"] == "promoted"
    assert body["candidate"]["promoted_build_id"] == body["build"]["build"]["build_id"]
    assert body["build"]["build"]["scope_id"] == f"candidate:{candidate['candidate_id']}"
    assert body["build"]["build"]["planned_count"] > 0
    assert body["build"]["batch"]["total_count"] == body["build"]["build"]["planned_count"]

    repeated = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"], "name": "Phase 56 promoted build again"},
    )
    assert repeated.status_code == 200
    repeated_body = repeated.json()
    assert repeated_body["created"] is False
    assert repeated_body["build"]["build"]["build_id"] == body["build"]["build"]["build_id"]


def test_candidate_promote_blocks_rejected_missing_and_can_auto_run():
    config = _config("phase56 checks")
    rejected = _candidate(status="rejected", position_family="SB_vs_BB")
    blocked = client.post(
        f"/knowledge-base/branch-candidates/{rejected['candidate_id']}/promote",
        json={"config_id": config["config_id"]},
    )
    assert blocked.status_code == 400

    missing_candidate = client.post("/knowledge-base/branch-candidates/missing/promote", json={"config_id": config["config_id"]})
    assert missing_candidate.status_code == 404

    candidate = _candidate(position_family="CO_vs_BTN")
    missing_config = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": "missing_config"},
    )
    assert missing_config.status_code == 404

    auto_run = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"], "auto_run": True, "max_items": 1},
    )
    assert auto_run.status_code == 200
    auto_body = auto_run.json()
    assert auto_body["created"] is True
    assert auto_body["build"]["build"]["solved_count"] >= 1
