from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=66).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(name: str):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": "BTN_vs_BB",
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": name,
                "recommended_scope_name": f"BTN vs BB {name}",
            },
            "priority": 66,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str, max_boards: int = 1):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={
            "preset_id": "smoke",
            "overrides": {"max_boards": max_boards, "hands_per_board": 1},
            "notes": "token",
        },
    )
    assert response.status_code == 200
    return response.json()


def _audit(config_id: str, action: str = "promote_ready", limit: int = 3, include_promoted: bool = False):
    response = client.post(
        "/knowledge-base/branch-candidate-plan-queue/audit",
        json={
            "config_id": config_id,
            "intended_action": action,
            "include_promoted": include_promoted,
            "include_rejected": False,
            "limit": limit,
        },
    )
    assert response.status_code == 200
    return response.json()


def _bulk(config_id: str, action: str, token=None, limit: int = 1, include_promoted: bool = False):
    return client.post(
        "/knowledge-base/branch-candidate-plan-queue/bulk-action",
        json={
            "config_id": config_id,
            "action": action,
            "limit": limit,
            "include_promoted": include_promoted,
            "stop_on_error": True,
            "audit_token": token,
        },
    )


def test_audit_ok_issues_token():
    config = _config("phase66 token")
    candidate = _candidate("phase66_token")
    _save_plan(candidate["candidate_id"])

    audit = _audit(config["config_id"], "promote_ready")

    assert audit["can_run_bulk"] is True
    assert audit["audit_token"]
    assert audit["audit_token_expires_at"]


def test_promote_ready_without_token_is_rejected():
    config = _config("phase66 missing")
    candidate = _candidate("phase66_missing")
    _save_plan(candidate["candidate_id"])

    response = _bulk(config["config_id"], "promote_ready", token=None)

    assert response.status_code == 403
    assert "Audit token is required" in response.text


def test_promote_ready_with_token_succeeds():
    config = _config("phase66 success")
    candidate = _candidate("phase66_success")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"], "promote_ready")

    response = _bulk(config["config_id"], "promote_ready", token=audit["audit_token"])

    assert response.status_code == 200
    body = response.json()
    assert body["done_count"] == 1
    assert body["items"][0]["candidate"]["candidate_id"] == candidate["candidate_id"]


def test_audit_token_is_one_time_use():
    config = _config("phase66 reuse")
    candidate = _candidate("phase66_reuse")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"], "promote_ready")

    first = _bulk(config["config_id"], "promote_ready", token=audit["audit_token"])
    second = _bulk(config["config_id"], "promote_ready", token=audit["audit_token"])

    assert first.status_code == 200
    assert second.status_code == 403
    assert "already used" in second.text


def test_preview_token_does_not_authorize_promote():
    config = _config("phase66 mismatch")
    candidate = _candidate("phase66_mismatch")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"], "preview_ready")

    response = _bulk(config["config_id"], "promote_ready", token=audit["audit_token"])

    assert response.status_code == 403
    assert "action does not match" in response.text


def test_queue_change_after_audit_rejects_token():
    config = _config("phase66 changed")
    candidate = _candidate("phase66_changed")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"], "promote_ready")
    changed = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={
            "preset_id": "small",
            "overrides": {"max_boards": 2, "hands_per_board": 1},
            "notes": "changed",
        },
    )
    assert changed.status_code == 200

    response = _bulk(config["config_id"], "promote_ready", token=audit["audit_token"])

    assert response.status_code == 403
    assert "queue changed" in response.text
