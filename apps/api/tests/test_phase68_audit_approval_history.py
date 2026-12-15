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
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=68).model_dump(mode="json"),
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
            "priority": 68,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "history"},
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


def _history(**params):
    response = client.get("/knowledge-base/branch-candidate-plan-queue/audit-approvals", params=params)
    assert response.status_code == 200
    return response.json()


def test_audit_approval_appears_in_history():
    config = _config("phase68 history")
    candidate = _candidate("phase68_history")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    body = _history(limit=20)
    approval = next(item for item in body["approvals"] if item["token"] == audit["audit_token"])

    assert approval["is_active"] is True
    assert approval["is_used"] is False
    assert approval["candidate_ids"]
    assert approval["check_statuses"]["has_target_items"] == "ok"


def test_bulk_action_marks_history_approval_used():
    config = _config("phase68 used")
    candidate = _candidate("phase68_used")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    bulk = client.post(
        "/knowledge-base/branch-candidate-plan-queue/bulk-action",
        json={
            "config_id": config["config_id"],
            "action": "promote_ready",
            "limit": 1,
            "include_promoted": False,
            "stop_on_error": True,
            "audit_token": audit["audit_token"],
        },
    )
    assert bulk.status_code == 200

    body = _history(limit=20)
    approval = next(item for item in body["approvals"] if item["token"] == audit["audit_token"])
    assert approval["is_used"] is True
    assert approval["is_active"] is False
    assert approval["used_at"] is not None


def test_expired_approval_is_reported_as_expired():
    config = _config("phase68 expired")
    candidate = _candidate("phase68_expired")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        approval.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.commit()

    body = _history(limit=20)
    approval = next(item for item in body["approvals"] if item["token"] == audit["audit_token"])
    assert approval["is_expired"] is True
    assert approval["is_active"] is False


def test_active_only_returns_only_active_approvals():
    config = _config("phase68 active only")
    active_candidate = _candidate("phase68_active")
    expired_candidate = _candidate("phase68_active_expired")
    _save_plan(active_candidate["candidate_id"])
    _save_plan(expired_candidate["candidate_id"])
    active_audit = _audit(config["config_id"])
    expired_audit = _audit(config["config_id"])
    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, expired_audit["audit_token"])
        assert approval is not None
        approval.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.commit()

    body = _history(limit=50, active_only=True)
    tokens = {item["token"] for item in body["approvals"]}

    assert active_audit["audit_token"] in tokens
    assert expired_audit["audit_token"] not in tokens
    assert all(item["is_active"] for item in body["approvals"])


def test_intended_action_filter_works():
    config = _config("phase68 action filter")
    candidate = _candidate("phase68_action")
    _save_plan(candidate["candidate_id"])
    promote_audit = _audit(config["config_id"], "promote_ready")
    preview_audit = _audit(config["config_id"], "preview_ready")

    body = _history(limit=50, intended_action="preview_ready")
    tokens = {item["token"] for item in body["approvals"]}

    assert preview_audit["audit_token"] in tokens
    assert promote_audit["audit_token"] not in tokens
    assert all(item["intended_action"] == "preview_ready" for item in body["approvals"])


def test_history_counters_are_computed_for_returned_rows():
    config = _config("phase68 counters")
    candidate = _candidate("phase68_counters")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    body = _history(limit=50)

    assert any(item["token"] == audit["audit_token"] for item in body["approvals"])
    assert body["active_count"] == len([item for item in body["approvals"] if item["is_active"]])
    assert body["used_count"] == len([item for item in body["approvals"] if item["is_used"]])
    assert body["expired_count"] == len([item for item in body["approvals"] if item["is_expired"]])
