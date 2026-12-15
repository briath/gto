import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings


client = TestClient(app)
FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "advice_smoke"


def test_advice_fixture_seed_endpoint_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_DEBUG_ADVICE_SEED", raising=False)
    fixture = _fixture("exact_library_answer")

    response = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture))

    assert response.status_code == 404


def test_advice_fixture_cleanup_endpoint_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_DEBUG_ADVICE_SEED", raising=False)

    response = client.post(
        "/debug/advice-fixture-cleanup",
        json={"case_id": "case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded"},
    )

    assert response.status_code == 404


def test_advice_fixture_audit_endpoint_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_DEBUG_ADVICE_SEED", raising=False)

    response = client.get("/debug/advice-fixture-audit")

    assert response.status_code == 404


def test_advice_fixture_audit_summary_endpoint_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_DEBUG_ADVICE_SEED", raising=False)

    response = client.get("/debug/advice-fixture-audit/summary")

    assert response.status_code == 404


def test_advice_fixture_audit_endpoint_requires_debug_token_when_configured(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")

    missing = client.get("/debug/advice-fixture-audit")
    wrong = client.get("/debug/advice-fixture-audit", headers={"X-Debug-Token": "wrong"})

    assert missing.status_code == 403
    assert wrong.status_code == 403


def test_advice_fixture_audit_summary_requires_debug_token_when_configured(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")

    missing = client.get("/debug/advice-fixture-audit/summary")
    wrong = client.get("/debug/advice-fixture-audit/summary", headers={"X-Debug-Token": "wrong"})

    assert missing.status_code == 403
    assert wrong.status_code == 403


def test_advice_fixture_seed_requires_debug_token_when_configured(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")
    fixture = _fixture("exact_library_answer")

    missing = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture))
    wrong = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture), headers={"X-Debug-Token": "wrong"})

    assert missing.status_code == 403
    assert wrong.status_code == 403


def test_advice_fixture_cleanup_requires_debug_token_when_configured(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")

    missing = client.post(
        "/debug/advice-fixture-cleanup",
        json={"case_id": "case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded"},
    )
    wrong = client.post(
        "/debug/advice-fixture-cleanup",
        json={"case_id": "case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded"},
        headers={"X-Debug-Token": "wrong"},
    )

    assert missing.status_code == 403
    assert wrong.status_code == 403


def test_advice_fixture_seed_accepts_valid_debug_token(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")
    fixture = _fixture("exact_library_answer")

    seed = client.post(
        "/debug/advice-fixture-seed",
        json=_seed_payload(fixture),
        headers={"X-Debug-Token": "secret-token"},
    )

    assert seed.status_code == 200
    assert seed.json()["status"] == "seeded"


def test_advice_fixture_seed_writes_audit_event(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase106_seed"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    audit = client.get(f"/debug/advice-fixture-audit?seed_run_id={seed_run_id}&action=seed")

    assert seed.status_code == 200
    assert audit.status_code == 200
    body = audit.json()
    assert body["total_count"] == 1
    assert body["events"][0]["case_id"] == fixture["case_id"]
    assert body["events"][0]["result_status"] == "seeded"
    assert body["events"][0]["success"] is True
    assert body["events"][0]["solution_id"] == seed.json()["solution_id"]


def test_advice_fixture_repeat_seed_writes_already_exists_audit_event(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase106_repeat_seed"

    first = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    second = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    audit = client.get(f"/debug/advice-fixture-audit?seed_run_id={seed_run_id}&action=seed")

    assert first.status_code == 200
    assert second.status_code == 200
    statuses = [event["result_status"] for event in audit.json()["events"]]
    assert statuses == ["already_exists", "seeded"]


def test_advice_fixture_seed_endpoint_enables_exact_library(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture))
    advice = client.post("/decision/advice", json=fixture["request"])

    assert seed.status_code == 200
    assert seed.json()["status"] == "seeded"
    assert advice.status_code == 200
    assert advice.json()["source"] == "library"
    assert advice.json()["best_action"]["label"] == "Bet 4.0"


def test_advice_fixture_cleanup_deletes_seeded_exact_library(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase104_delete"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    cleanup = client.post("/debug/advice-fixture-cleanup", json=_cleanup_payload(fixture, seed.json(), seed_run_id))
    advice = client.post("/decision/advice", json=fixture["request"])

    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "deleted"
    assert cleanup.json()["deleted"] is True
    assert advice.status_code == 200
    assert advice.json()["status"] == "no_solution"
    assert advice.json()["source"] == "none"


def test_advice_fixture_cleanup_delete_writes_audit_event(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase106_cleanup"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    cleanup = client.post("/debug/advice-fixture-cleanup", json=_cleanup_payload(fixture, seed.json(), seed_run_id))
    audit = client.get(f"/debug/advice-fixture-audit?seed_run_id={seed_run_id}&action=cleanup")

    assert cleanup.status_code == 200
    assert audit.status_code == 200
    body = audit.json()
    assert body["total_count"] == 1
    assert body["events"][0]["result_status"] == "deleted"
    assert body["events"][0]["success"] is True


def test_advice_fixture_audit_summary_aggregates_seed_and_cleanup(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase107_summary"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    cleanup = client.post("/debug/advice-fixture-cleanup", json=_cleanup_payload(fixture, seed.json(), seed_run_id))
    summary = client.get(f"/debug/advice-fixture-audit/summary?seed_run_id={seed_run_id}")

    assert cleanup.status_code == 200
    assert summary.status_code == 200
    body = summary.json()
    assert body["total_count"] == 2
    assert body["action_counts"] == {"cleanup": 1, "seed": 1}
    assert body["status_counts"] == {"deleted": 1, "seeded": 1}
    assert body["success_count"] == 2
    assert body["failure_count"] == 0
    assert body["case_ids"] == [fixture["case_id"]]
    assert body["seed_run_ids"] == [seed_run_id]
    assert body["latest_event_at"]


def test_advice_fixture_audit_summary_filters_by_case_id(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    exact = _fixture("exact_library_answer")
    similar = _fixture("similar_solution")
    seed_run_id = "phase107_case_filter"

    client.post("/debug/advice-fixture-seed", json=_seed_payload(exact, seed_run_id=seed_run_id))
    client.post("/debug/advice-fixture-seed", json=_seed_payload(similar, seed_run_id=seed_run_id))
    summary = client.get(f"/debug/advice-fixture-audit/summary?seed_run_id={seed_run_id}&case_id={similar['case_id']}")

    assert summary.status_code == 200
    body = summary.json()
    assert body["total_count"] == 1
    assert body["case_ids"] == [similar["case_id"]]


def test_advice_fixture_cleanup_skipped_writes_audit_event(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    solution = _create_non_seeded_solution(fixture)

    cleanup = client.post(
        "/debug/advice-fixture-cleanup",
        json={
            "case_id": fixture["case_id"],
            "seed_run_id": "phase106_skipped",
            "cleanup_tag": "advice_quality_gate",
            "spot_id": solution.spot_id,
            "config_id": solution.config_id,
            "solution_id": solution.solution_id,
            "cleanup_mode": "delete_seeded",
        },
    )
    audit = client.get("/debug/advice-fixture-audit?seed_run_id=phase106_skipped&action=cleanup&success=false")

    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "skipped"
    assert audit.status_code == 200
    assert audit.json()["total_count"] == 1
    assert audit.json()["events"][0]["result_status"] == "skipped"


def test_advice_fixture_cleanup_accepts_valid_debug_token(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    monkeypatch.setenv("DEBUG_ADVICE_FIXTURE_TOKEN", "secret-token")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase105_delete"
    headers = {"X-Debug-Token": "secret-token"}

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id), headers=headers)
    cleanup = client.post("/debug/advice-fixture-cleanup", json=_cleanup_payload(fixture, seed.json(), seed_run_id), headers=headers)

    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "deleted"


def test_advice_fixture_cleanup_noop_keeps_seeded_exact_library(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase104_noop"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    cleanup = client.post(
        "/debug/advice-fixture-cleanup",
        json={**_cleanup_payload(fixture, seed.json(), seed_run_id), "cleanup_mode": "noop"},
    )
    advice = client.post("/decision/advice", json=fixture["request"])

    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "noop"
    assert advice.status_code == 200
    assert advice.json()["source"] == "library"


def test_advice_fixture_cleanup_repeat_returns_not_found(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    seed_run_id = "phase104_repeat"

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture, seed_run_id=seed_run_id))
    payload = _cleanup_payload(fixture, seed.json(), seed_run_id)
    first = client.post("/debug/advice-fixture-cleanup", json=payload)
    second = client.post("/debug/advice-fixture-cleanup", json=payload)

    assert first.json()["status"] == "deleted"
    assert second.status_code == 200
    assert second.json()["status"] == "not_found"


def test_advice_fixture_cleanup_refuses_non_seeded_solution(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("exact_library_answer")
    solution = _create_non_seeded_solution(fixture)

    cleanup = client.post(
        "/debug/advice-fixture-cleanup",
        json={
            "case_id": fixture["case_id"],
            "cleanup_tag": "advice_quality_gate",
            "spot_id": solution.spot_id,
            "config_id": solution.config_id,
            "solution_id": solution.solution_id,
            "cleanup_mode": "delete_seeded",
        },
    )

    assert cleanup.status_code == 200
    assert cleanup.json()["status"] == "skipped"
    assert cleanup.json()["warnings"]


def test_advice_fixture_seed_endpoint_enables_similar_library(monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_ADVICE_SEED", "true")
    fixture = _fixture("similar_solution")

    seed = client.post("/debug/advice-fixture-seed", json=_seed_payload(fixture))
    advice = client.post("/decision/advice", json=fixture["request"])

    assert seed.status_code == 200
    assert advice.status_code == 200
    body = advice.json()
    assert body["source"] == "similar_library"
    assert body["matched_spot_id"]
    assert body["matched_solution_id"]
    assert body["similarity_score"] is not None


def _fixture(case_id: str) -> dict:
    return json.loads((FIXTURE_DIR / f"{case_id}.json").read_text(encoding="utf-8"))


def _seed_payload(fixture: dict, seed_run_id: str = "test_seed") -> dict:
    setup = fixture["setup_solution"]
    analysis = {key: value for key, value in setup.items() if key != "situation"}
    return {
        "case_id": fixture["case_id"],
        "seed_run_id": seed_run_id,
        "situation": setup.get("situation") or fixture["request"]["situation"],
        "settings": fixture["request"]["settings"],
        "solver_kind": fixture["request"]["solver_kind"],
        "solver_version": fixture["request"].get("solver_version"),
        "config_name": fixture["request"]["config_name"],
        "analysis": analysis,
    }


def _cleanup_payload(fixture: dict, seed_body: dict, seed_run_id: str) -> dict:
    return {
        "case_id": fixture["case_id"],
        "seed_run_id": seed_run_id,
        "cleanup_tag": "advice_quality_gate",
        "spot_id": seed_body["spot_id"],
        "config_id": seed_body["config_id"],
        "solution_id": seed_body["solution_id"],
        "cleanup_mode": "delete_seeded",
    }


def _create_non_seeded_solution(fixture: dict):
    setup = fixture["setup_solution"]
    analysis = DecisionAnalysis.model_validate({key: value for key, value in setup.items() if key != "situation"})
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, PokerSituation.model_validate(fixture["request"]["situation"]))
        config = create_or_get_solver_config_version(
            db,
            SolverSettings.model_validate(fixture["request"]["settings"]),
            fixture["request"]["config_name"],
            fixture["request"]["solver_kind"],
            fixture["request"].get("solver_version"),
        )
        solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, analysis)
        db.expunge(solution)
        return solution
