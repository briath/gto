from fastapi.testclient import TestClient

from app.db.repositories import create_knowledge_base_event
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=69).model_dump(mode="json"),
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
            "priority": 69,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "detail"},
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
    return client.get(f"/knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}")


def test_approval_detail_returns_existing_approval():
    config = _config("phase69 detail")
    candidate = _candidate("phase69_detail")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    response = _detail(audit["audit_token"])

    assert response.status_code == 200
    body = response.json()
    assert body["approval"]["token"] == audit["audit_token"]
    assert candidate["candidate_id"] in body["candidate_ids"]


def test_approval_detail_unknown_token_returns_404():
    response = _detail("missing-token")

    assert response.status_code == 404


def test_approval_detail_contains_bulk_event_after_promote():
    config = _config("phase69 bulk")
    candidate = _candidate("phase69_bulk")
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

    response = _detail(audit["audit_token"])

    assert response.status_code == 200
    body = response.json()
    assert any(event["event_type"] == "candidate_bulk_promote" for event in body["bulk_events"])
    assert body["messages"]


def test_approval_detail_collects_build_ids_after_promote():
    config = _config("phase69 build ids")
    candidate = _candidate("phase69_build_ids")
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
    build_id = bulk.json()["items"][0]["build_id"]

    response = _detail(audit["audit_token"])

    assert response.status_code == 200
    assert build_id in response.json()["build_ids"]


def test_approval_detail_contains_candidate_ids_from_approval_and_events():
    config = _config("phase69 candidate ids")
    candidate = _candidate("phase69_candidate_ids")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])

    response = _detail(audit["audit_token"])

    assert response.status_code == 200
    assert candidate["candidate_id"] in response.json()["candidate_ids"]


def test_approval_detail_ignores_malformed_event_metadata():
    config = _config("phase69 malformed")
    candidate = _candidate("phase69_malformed")
    _save_plan(candidate["candidate_id"])
    audit = _audit(config["config_id"])
    with SessionLocal() as db:
        create_knowledge_base_event(
            db,
            event_type="candidate_bulk_promote",
            status="ok",
            message="Malformed metadata should not break detail.",
            metadata_json=f'{{"audit_token":"{audit["audit_token"]}",',
        )

    response = _detail(audit["audit_token"])

    assert response.status_code == 200
    body = response.json()
    assert any(message == "Malformed metadata should not break detail." for message in body["messages"])
