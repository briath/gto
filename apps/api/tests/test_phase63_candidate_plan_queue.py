from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=63).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(name: str, status: str = "planned"):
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
            "priority": 63,
            "status": status,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _save_plan(candidate_id: str, preset_id: str = "smoke"):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promotion-plan",
        json={"preset_id": preset_id, "overrides": {"max_boards": 1, "hands_per_board": 1}, "notes": "queued"},
    )
    assert response.status_code == 200
    return response.json()


def _queue(config_id: str, include_promoted: bool = False, include_rejected: bool = False):
    response = client.post(
        "/knowledge-base/branch-candidate-plan-queue",
        json={
            "config_id": config_id,
            "include_promoted": include_promoted,
            "include_rejected": include_rejected,
            "limit": 200,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_candidate_without_saved_plan_gets_needs_plan():
    config = _config("phase63 needs plan")
    candidate = _candidate("phase63_needs_plan")

    body = _queue(config["config_id"])
    item = next(item for item in body["items"] if item["candidate"]["candidate_id"] == candidate["candidate_id"])

    assert item["readiness"] == "needs_plan"
    assert item["recommended_action"] == "save_plan"


def test_candidate_with_valid_saved_plan_gets_ready():
    config = _config("phase63 ready")
    candidate = _candidate("phase63_ready")
    _save_plan(candidate["candidate_id"])

    body = _queue(config["config_id"])
    item = next(item for item in body["items"] if item["candidate"]["candidate_id"] == candidate["candidate_id"])

    assert item["readiness"] == "ready"
    assert item["recommended_action"] == "promote"
    assert item["estimated_spots"] > 0
    assert item["can_promote"] is True


def test_rejected_candidate_is_excluded_by_default():
    config = _config("phase63 rejected")
    candidate = _candidate("phase63_rejected", status="rejected")
    _save_plan(candidate["candidate_id"])

    body = _queue(config["config_id"])

    assert all(item["candidate"]["candidate_id"] != candidate["candidate_id"] for item in body["items"])


def test_promoted_candidate_is_excluded_by_default():
    config = _config("phase63 promoted excluded")
    candidate = _candidate("phase63_promoted_excluded")
    _save_plan(candidate["candidate_id"])
    promoted = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"]},
    )
    assert promoted.status_code == 200

    body = _queue(config["config_id"])

    assert all(item["candidate"]["candidate_id"] != candidate["candidate_id"] for item in body["items"])


def test_include_promoted_returns_already_promoted():
    config = _config("phase63 promoted included")
    candidate = _candidate("phase63_promoted_included")
    _save_plan(candidate["candidate_id"])
    promoted = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"]},
    )
    assert promoted.status_code == 200

    body = _queue(config["config_id"], include_promoted=True)
    item = next(item for item in body["items"] if item["candidate"]["candidate_id"] == candidate["candidate_id"])

    assert item["readiness"] == "already_promoted"
    assert item["recommended_action"] == "run_build"


def test_plan_queue_summary_counters_are_counted():
    config = _config("phase63 counters")
    needs_plan = _candidate("phase63_counter_needs")
    ready = _candidate("phase63_counter_ready")
    _save_plan(ready["candidate_id"])

    body = _queue(config["config_id"])
    relevant = [item for item in body["items"] if item["candidate"]["candidate_id"] in {needs_plan["candidate_id"], ready["candidate_id"]}]

    assert {item["readiness"] for item in relevant} == {"needs_plan", "ready"}
    assert body["ready_count"] >= 1
    assert body["needs_plan_count"] >= 1
