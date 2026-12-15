from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=76).model_dump(mode="json"),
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
            "priority": 76,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "phase76"},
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


def test_candidate_promote_manual_event_is_created():
    response = client.post(
        "/knowledge-base/manual-action-events",
        json={
            "action": "candidate_promote",
            "candidate_id": "kbc_phase76_promote",
            "require_text": "PROMOTE",
            "checks": [{"label": "preview", "status": "warning"}],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["event"]["event_type"] == "candidate_manual_promote_confirmed"
    assert body["event"]["status"] == "ok"


def test_build_run_manual_event_is_created():
    response = client.post(
        "/knowledge-base/manual-action-events",
        json={
            "action": "build_run",
            "build_id": "kb_phase76_build",
            "max_items": 5,
            "require_text": "RUN",
            "checks": [{"label": "batch", "status": "ok"}],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["event"]["event_type"] == "manual_build_run_confirmed"
    assert body["event"]["build_id"] == "kb_phase76_build"


def test_manual_event_missing_required_id_returns_400():
    response = client.post(
        "/knowledge-base/manual-action-events",
        json={"action": "build_run", "require_text": "RUN"},
    )

    assert response.status_code == 400


def test_manual_event_wrong_confirmation_text_returns_400():
    response = client.post(
        "/knowledge-base/manual-action-events",
        json={"action": "candidate_promote", "candidate_id": "kbc_wrong_text", "require_text": "RUN"},
    )

    assert response.status_code == 400


def test_approval_detail_finds_manual_event_by_from_approval():
    config = _config("phase76 approval detail")
    candidate = _candidate("phase76_detail")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    event = client.post(
        "/knowledge-base/manual-action-events",
        json={
            "action": "candidate_build_run",
            "candidate_id": candidate["candidate_id"],
            "from_approval": audit["audit_token"],
            "mode": "smoke",
            "max_items": 5,
            "require_text": "RUN",
            "checks": [{"label": "promoted build", "status": "warning"}],
        },
    )
    assert event.status_code == 200

    detail = client.get(f"/knowledge-base/branch-candidate-plan-queue/audit-approvals/{audit['audit_token']}")

    assert detail.status_code == 200
    event_types = [item["event_type"] for item in detail.json()["related_events"]]
    assert "candidate_manual_build_run_confirmed" in event_types
