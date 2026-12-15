from fastapi.testclient import TestClient

from app.db.repositories import get_branch_candidate, get_candidate_audit_approval_by_token, save_branch_candidate_promotion_plan
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=70).model_dump(mode="json"),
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
            "priority": 70,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str, preset_id: str = "smoke", notes: str = "phase70"):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": preset_id, "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": notes},
    )
    assert response.status_code == 200
    return response.json()


def _audit(config_id: str):
    response = client.post(
        "/knowledge-base/branch-candidate-plan-queue/audit",
        json={
            "config_id": config_id,
            "intended_action": "promote_ready",
            "include_promoted": False,
            "include_rejected": False,
            "limit": 1,
        },
    )
    assert response.status_code == 200
    return response.json()


def _detail(token: str):
    response = client.get(f"/knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}")
    assert response.status_code == 200
    return response.json()


def test_audit_approval_detail_has_unchanged_queue_snapshot_immediately():
    config = _config("phase70 unchanged")
    candidate = _candidate("phase70_unchanged")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    body = _detail(audit["audit_token"])

    assert body["queue_changed"] is False
    assert body["current_queue_fingerprint"] == body["approval"]["queue_fingerprint"]
    assert any(item["candidate_id"] == candidate["candidate_id"] and item["change_type"] == "unchanged" for item in body["queue_diff"])


def test_audit_approval_snapshot_is_persisted_in_database():
    config = _config("phase70 persisted")
    candidate = _candidate("phase70_persisted")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        snapshot = approval.queue_snapshot

    assert snapshot["items"]
    assert snapshot["items"][0]["candidate_id"] == candidate["candidate_id"]


def test_audit_approval_detail_detects_plan_change_after_audit():
    config = _config("phase70 updated")
    candidate = _candidate("phase70_updated")
    _save_plan(candidate["candidate_id"], preset_id="smoke", notes="before")
    audit = _audit(config["config_id"])

    with SessionLocal() as db:
        candidate_row = get_branch_candidate(db, candidate["candidate_id"])
        assert candidate_row is not None
        save_branch_candidate_promotion_plan(
            db,
            candidate_row,
            preset_id="small",
            overrides={"max_boards": 2, "hands_per_board": 1},
            notes="after",
        )

    body = _detail(audit["audit_token"])

    assert body["queue_changed"] is True
    changed = [item for item in body["queue_diff"] if item["candidate_id"] == candidate["candidate_id"]]
    assert changed
    assert changed[0]["change_type"] in {"updated", "readiness_changed"}


def test_audit_approval_detail_detects_bulk_promotion_queue_change():
    config = _config("phase70 promoted")
    candidate = _candidate("phase70_promoted")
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

    body = _detail(audit["audit_token"])

    assert body["queue_changed"] is True
    changed = [item for item in body["queue_diff"] if item["candidate_id"] == candidate["candidate_id"]]
    assert changed
    assert changed[0]["change_type"] in {"removed", "build_changed", "readiness_changed"}


def test_audit_approval_detail_handles_legacy_approval_without_snapshot():
    config = _config("phase70 legacy")
    candidate = _candidate("phase70_legacy")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    with SessionLocal() as db:
        approval = get_candidate_audit_approval_by_token(db, audit["audit_token"])
        assert approval is not None
        approval.queue_snapshot_json = "{}"
        db.commit()

    body = _detail(audit["audit_token"])

    assert body["queue_diff"]
    changed = [item for item in body["queue_diff"] if item["candidate_id"] == candidate["candidate_id"]]
    assert changed
    assert "limited snapshot" in changed[0]["message"].lower()
