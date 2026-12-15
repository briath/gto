from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=57).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate(position_family="BTN_vs_BB", status="planned"):
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": position_family,
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": f"{position_family} Flop 20bb",
            },
            "status": status,
            "priority": 57,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def _promote(candidate_id: str, config_id: str):
    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate_id}/promote",
        json={"config_id": config_id, "name": "Phase 57 promoted candidate"},
    )
    assert response.status_code == 200
    return response.json()


def test_candidate_build_status_before_and_after_promotion_and_smoke_run():
    config = _config("phase57 workflow")
    candidate = _candidate()

    before = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/build-status")
    assert before.status_code == 200
    assert before.json()["next_action"] == "promote_first"
    assert before.json()["build"] is None

    promoted = _promote(candidate["candidate_id"], config["config_id"])
    assert promoted["created"] is True

    status = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/build-status")
    assert status.status_code == 200
    body = status.json()
    assert body["build"]["build"]["build_id"] == promoted["build"]["build"]["build_id"]
    assert body["next_action"] == "run_smoke"

    run = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/build-run",
        json={"mode": "smoke"},
    )
    assert run.status_code == 200
    run_body = run.json()
    assert run_body["readiness"]["solved_count"] >= 1
    assert run_body["next_action"] in {"run_next_chunk", "request_activation_decision", "ready_for_activation", "inspect_failures"}


def test_candidate_build_workflow_activation_wrapper_and_errors():
    config = _config("phase57 wrappers")
    candidate = _candidate(position_family="CO_vs_BTN")
    _promote(candidate["candidate_id"], config["config_id"])

    activation = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/activation-decision")
    assert activation.status_code == 200
    assert activation.json()["activation_decision"] is not None

    unpromoted = _candidate(position_family="SB_vs_BB")
    blocked_run = client.post(f"/knowledge-base/branch-candidates/{unpromoted['candidate_id']}/build-run", json={"mode": "smoke"})
    assert blocked_run.status_code == 400

    missing = client.get("/knowledge-base/branch-candidates/missing/build-status")
    assert missing.status_code == 404
