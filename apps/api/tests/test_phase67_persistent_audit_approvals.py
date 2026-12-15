from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.db.repositories import get_candidate_audit_approval_by_token
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=67).model_dump(mode="json"),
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
            "priority": 67,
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
            "notes": "persistent approval",
        },
    )
    assert response.status_code == 200
    return response.json()


def _audit(config_id: str, action: str = "promote_ready", limit: int = 1):
    response = client.post(
        "/knowledge-base/branch-candidate-plan-queue/audit",
        json={
            "config_id": config_id,
            "intended_action": action,
            "include_promoted": False,
            "include_rejected": False,
            "limit": limit,
        },
    )
    assert response.status_code == 200
    return response.json()


def _bulk(config_id: str, action: str, token: str, limit: int = 1):
    return client.post(
        "/knowledge-base/branch-candidate-plan-queue/bulk-action",
        json={
            "config_id": config_id,
            "action": action,
            "limit": limit,
            "include_promoted": False,
            "stop_on_error": True,
            "audit_token": token,
        },
    )


def test_audit_creates_persistent_approval_row():
    config = _config("phase67 create")
    candidate = _candidate("phase67_create")
    _save_plan(candidate["candidate_id"])

    audit = _audit(config["config_id"])

    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        assert approval.config_id == config["config_id"]
        assert approval.intended_action == "promote_ready"
        assert approval.used_at is None


def test_bulk_with_token_marks_approval_used():
    config = _config("phase67 used")
    candidate = _candidate("phase67_used")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    response = _bulk(config["config_id"], "promote_ready", audit["audit_token"])

    assert response.status_code == 200
    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        assert approval.used_at is not None


def test_reusing_persistent_token_fails_after_used_at_set():
    config = _config("phase67 reuse")
    candidate = _candidate("phase67_reuse")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    first = _bulk(config["config_id"], "promote_ready", audit["audit_token"])
    second = _bulk(config["config_id"], "promote_ready", audit["audit_token"])

    assert first.status_code == 200
    assert second.status_code == 403
    assert "already used" in second.text


def test_token_can_be_read_from_new_session_before_use():
    config = _config("phase67 session")
    candidate = _candidate("phase67_session")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        assert approval.token == audit["audit_token"]
        assert approval.candidate_ids


def test_queue_change_after_persistent_approval_rejects_token():
    config = _config("phase67 changed")
    candidate = _candidate("phase67_changed")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    changed = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={
            "preset_id": "small",
            "overrides": {"max_boards": 2, "hands_per_board": 1},
            "notes": "changed",
        },
    )
    assert changed.status_code == 200

    response = _bulk(config["config_id"], "promote_ready", audit["audit_token"])

    assert response.status_code == 403
    assert "queue changed" in response.text


def test_expired_persistent_approval_rejects_token():
    config = _config("phase67 expired")
    candidate = _candidate("phase67_expired")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        approval.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.commit()

    response = _bulk(config["config_id"], "promote_ready", audit["audit_token"])

    assert response.status_code == 403
    assert "expired" in response.text
