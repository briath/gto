from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=64).model_dump(mode="json"),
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
            "priority": 64,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "bulk ready"},
    )
    assert response.status_code == 200
    return response.json()


def _audit_token(config_id: str, action: str, limit: int = 3, include_promoted: bool = False):
    response = client.post(
        "/knowledge-base/branch-candidate-plan-queue/audit",
        json={
            "config_id": config_id,
            "intended_action": action,
            "limit": limit,
            "include_promoted": include_promoted,
            "include_rejected": False,
        },
    )
    assert response.status_code == 200
    return response.json()["audit_token"]


def _bulk(config_id: str, action: str, limit: int = 3, include_promoted: bool = False, audit_token=None):
    return client.post(
        "/knowledge-base/branch-candidate-plan-queue/bulk-action",
        json={
            "config_id": config_id,
            "action": action,
            "limit": limit,
            "include_promoted": include_promoted,
            "stop_on_error": True,
            "audit_token": audit_token,
        },
    )


def test_bulk_preview_ready_does_not_change_candidate_status():
    config = _config("phase64 preview")
    candidate = _candidate("phase64_preview_ready")
    _save_plan(candidate["candidate_id"])

    response = _bulk(config["config_id"], "preview_ready", limit=1)

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["processed_count"] == 1
    assert body["items"][0]["status"] == "planned"
    read_back = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}").json()
    assert read_back["status"] != "promoted"


def test_bulk_promote_ready_promotes_candidate():
    config = _config("phase64 promote")
    candidate = _candidate("phase64_promote_ready")
    _save_plan(candidate["candidate_id"])

    token = _audit_token(config["config_id"], "promote_ready", limit=1)
    response = _bulk(config["config_id"], "promote_ready", limit=1, audit_token=token)

    assert response.status_code == 200
    body = response.json()
    assert body["done_count"] == 1
    assert body["items"][0]["status"] == "done"
    assert body["items"][0]["build_id"]
    read_back = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}").json()
    assert read_back["status"] == "promoted"
    assert read_back["promoted_build_id"] == body["items"][0]["build_id"]


def test_bulk_promote_ready_respects_limit():
    config = _config("phase64 limit")
    first = _candidate("phase64_limit_one")
    second = _candidate("phase64_limit_two")
    _save_plan(first["candidate_id"])
    _save_plan(second["candidate_id"])

    token = _audit_token(config["config_id"], "promote_ready", limit=1)
    response = _bulk(config["config_id"], "promote_ready", limit=1, audit_token=token)

    assert response.status_code == 200
    body = response.json()
    assert body["processed_count"] == 1
    promoted_ids = {item["candidate"]["candidate_id"] for item in body["items"]}
    assert len(promoted_ids & {first["candidate_id"], second["candidate_id"]}) == 1


def test_bulk_run_promoted_smoke_runs_for_promoted_candidate():
    config = _config("phase64 smoke")
    candidate = _candidate("phase64_smoke")
    _save_plan(candidate["candidate_id"])
    promote_token = _audit_token(config["config_id"], "promote_ready", limit=1)
    promoted = _bulk(config["config_id"], "promote_ready", limit=1, audit_token=promote_token)
    assert promoted.status_code == 200

    smoke_token = _audit_token(config["config_id"], "run_promoted_smoke", limit=1, include_promoted=True)
    response = _bulk(config["config_id"], "run_promoted_smoke", limit=1, include_promoted=True, audit_token=smoke_token)

    assert response.status_code == 200
    body = response.json()
    assert body["processed_count"] == 1
    assert body["done_count"] == 1
    assert body["items"][0]["status"] == "done"
    assert body["items"][0]["build_id"]


def test_bulk_invalid_action_returns_422():
    config = _config("phase64 invalid")

    response = _bulk(config["config_id"], "delete_everything", limit=1)

    assert response.status_code == 422


def test_bulk_response_counters_are_correct_for_preview():
    config = _config("phase64 counters")
    candidate = _candidate("phase64_counters")
    _save_plan(candidate["candidate_id"])

    response = _bulk(config["config_id"], "preview_ready", limit=1)

    assert response.status_code == 200
    body = response.json()
    assert body["processed_count"] == 1
    assert body["done_count"] == 0
    assert body["skipped_count"] == 0
    assert body["failed_count"] == 0
    assert body["items"][0]["status"] == "planned"
