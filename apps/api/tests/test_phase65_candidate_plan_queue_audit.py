from fastapi.testclient import TestClient

from app.db.repositories import create_branch_candidate
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=65).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(name: str, position_family: str = "BTN_vs_BB"):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": position_family,
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": name,
                "recommended_scope_name": f"{position_family} {name}",
            },
            "priority": 65,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "audit"},
    )
    assert response.status_code == 200
    return response.json()


def _audit(config_id: str, action: str = "promote_ready", include_promoted: bool = False, limit: int = 25):
    return client.post(
        "/knowledge-base/branch-candidate-plan-queue/audit",
        json={
            "config_id": config_id,
            "intended_action": action,
            "include_promoted": include_promoted,
            "include_rejected": False,
            "limit": limit,
        },
    )


def test_empty_queue_for_promote_ready_is_blocked():
    config = _config("phase65 empty")

    response = _audit(config["config_id"], "promote_ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "blocked"
    assert body["can_run_bulk"] is False
    assert any(check["name"] == "has_target_items" and check["status"] == "blocked" for check in body["checks"])


def test_ready_candidate_for_promote_ready_is_ok():
    config = _config("phase65 ready")
    candidate = _candidate("phase65_ready")
    _save_plan(candidate["candidate_id"])

    response = _audit(config["config_id"], "promote_ready", limit=1)

    assert response.status_code == 200
    body = response.json()
    has_target = next(check for check in body["checks"] if check["name"] == "has_target_items")
    assert has_target["status"] == "ok"
    assert body["can_run_bulk"] is True


def test_blocked_candidate_adds_warning_check():
    config = _config("phase65 blocked")
    candidate = _candidate("phase65_blocked", position_family="UTG_vs_MP")
    _save_plan(candidate["candidate_id"])

    response = _audit(config["config_id"], "preview_ready")

    assert response.status_code == 200
    body = response.json()
    blocked_check = next(check for check in body["checks"] if check["name"] == "no_blocked_candidates")
    assert blocked_check["status"] == "warning"
    assert candidate["candidate_id"] in blocked_check["affected_candidate_ids"]


def test_duplicate_branch_shapes_add_warning():
    config = _config("phase65 duplicate")
    first = _candidate("phase65_duplicate")
    with SessionLocal() as db:
        forced = create_branch_candidate(
            db,
            "phase65_duplicate_forced",
            None,
            "BTN_vs_BB",
            "flop",
            "20bb",
            "phase65_duplicate",
            "BTN vs BB duplicate forced",
            priority=65,
            status="planned",
        )
        second_id = forced.candidate_id
    _save_plan(first["candidate_id"])
    _save_plan(second_id)

    response = _audit(config["config_id"], "preview_ready")

    assert response.status_code == 200
    body = response.json()
    duplicate_check = next(check for check in body["checks"] if check["name"] == "no_duplicate_branch_shapes")
    assert duplicate_check["status"] == "warning"


def test_run_promoted_smoke_without_promoted_is_blocked():
    config = _config("phase65 smoke none")

    response = _audit(config["config_id"], "run_promoted_smoke", include_promoted=True)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "blocked"
    assert body["can_run_bulk"] is False


def test_audit_records_kb_event():
    config = _config("phase65 event")
    candidate = _candidate("phase65_event")
    _save_plan(candidate["candidate_id"])

    response = _audit(config["config_id"], "promote_ready")
    assert response.status_code == 200

    events = client.get("/knowledge-base/events", params={"limit": 5})
    assert events.status_code == 200
    assert any(event["event_type"] == "candidate_plan_queue_audit" for event in events.json())
