from fastapi.testclient import TestClient

from app.db.repositories import get_knowledge_base_build, list_batch_solve_items, refresh_batch_counts, update_knowledge_base_build
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=58).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate():
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": "BTN_vs_BB",
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": "BTN vs BB Flop 20bb",
            },
            "priority": 58,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _promote(candidate_id: str, config_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promote",
        json={"config_id": config_id, "name": "Phase 58 promoted candidate"},
    )
    assert response.status_code == 200
    return response.json()


def _force_one_failed_item(build_id: str, attempt_count: int = 1):
    db = SessionLocal()
    try:
        build = get_knowledge_base_build(db, build_id)
        assert build is not None
        item = list_batch_solve_items(db, build.batch_id)[0]
        item.status = "failed"
        item.error = "phase58 synthetic failure"
        item.attempt_count = attempt_count
        db.commit()
        refresh_batch_counts(db, build.batch_id)
        update_knowledge_base_build(db, build, failed_count=1)
        return item.id
    finally:
        db.close()


def test_candidate_failures_endpoint_and_retry_without_run():
    config = _config("phase58 failures")
    unpromoted = _candidate()
    blocked = client.get(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/failures")
    assert blocked.status_code == 400

    promoted = _promote(unpromoted["candidate_id"], config["config_id"])
    build_id = promoted["build"]["build"]["build_id"]
    no_failures = client.get(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/failures")
    assert no_failures.status_code == 200
    assert no_failures.json()["recommendation"] == "no_failures"

    failed_item_id = _force_one_failed_item(build_id)
    failures = client.get(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/failures")
    assert failures.status_code == 200
    body = failures.json()
    assert body["failed_count"] == 1
    assert body["recommendation"] == "retry_failed"
    assert body["failed_items"][0]["batch_item_id"] == failed_item_id
    assert body["failed_items"][0]["error"] == "phase58 synthetic failure"

    retried = client.post(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/retry-failed", json={"run_after_retry": False})
    assert retried.status_code == 200
    after_retry = client.get(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/failures").json()
    assert after_retry["failed_count"] == 0


def test_candidate_failures_retry_and_run_and_repeated_failure_recommendation():
    config = _config("phase58 retry run")
    candidate = _candidate()
    promoted = _promote(candidate["candidate_id"], config["config_id"])
    build_id = promoted["build"]["build"]["build_id"]

    _force_one_failed_item(build_id, attempt_count=3)
    failures = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/failures").json()
    assert failures["recommendation"] == "inspect_solver_config"

    rerun = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/retry-failed",
        json={"run_after_retry": True, "max_items": 1},
    )
    assert rerun.status_code == 200
    assert rerun.json()["readiness"]["solved_count"] >= 1

    missing = client.get("/knowledge-base/branch-candidates/missing/failures")
    assert missing.status_code == 404
