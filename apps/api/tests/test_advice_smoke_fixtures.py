import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.models import Base
from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal, engine
from app.main import app
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings


FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "advice_smoke"
client = TestClient(app)


def _fixture_paths():
    if not FIXTURE_DIR.exists():
        return []
    return sorted(FIXTURE_DIR.glob("*.json"))


@pytest.mark.parametrize("path", _fixture_paths())
def test_advice_smoke_fixture(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    _validate_fixture_shape(path, data)
    _seed_solution_if_needed(data)

    response = client.post("/decision/advice", json=data["request"])

    assert response.status_code == 200
    body = response.json()
    expected = data["expected"]
    assert body["status"] == expected["status"]
    assert body["source"] == expected["source"]
    assert isinstance(body["summary_ru"], str) and body["summary_ru"]
    assert isinstance(body["explanation_ru"], str) and body["explanation_ru"]
    assert isinstance(body["warnings"], list)
    assert isinstance(body["next_steps"], list)
    assert isinstance(body["advisor_response"], dict)

    for field in expected.get("required_fields", []):
        assert field in body, f"{data['case_id']} missing response field: {field}"

    if expected.get("requires_best_action"):
        assert body["best_action"] is not None
        assert body["actions"], "Action list should be present when best_action exists."
    else:
        assert body["best_action"] is None

    if expected.get("best_action_label"):
        assert body["best_action"]["label"] == expected["best_action_label"]
    if expected.get("best_action_category"):
        assert body["best_action"]["category"] == expected["best_action_category"]
    for field in expected.get("non_empty_fields", []):
        value = body.get(field)
        assert value is not None and value != "" and value != [], f"{data['case_id']} expected non-empty field: {field}"

    warning_text = " ".join(body["warnings"]).lower()
    for substring in expected.get("allowed_warning_substrings", []):
        assert substring.lower() in warning_text or substring.lower() in body["explanation_ru"].lower()

    if expected.get("forbid_exact_gto_mask"):
        assert body["source"] != "library"
        assert "Точное решение из базы" not in body["source_label_ru"]


def test_advice_smoke_fixtures_exist():
    if not _fixture_paths():
        pytest.skip("No advice smoke fixtures.")


def _validate_fixture_shape(path: Path, data: dict):
    required = {"case_id", "description", "request", "expected"}
    missing = required - set(data)
    assert not missing, f"Missing fixture fields: {sorted(missing)}"
    assert path.stem == data["case_id"]
    PokerSituation.model_validate(data["request"]["situation"])
    SolverSettings.model_validate(data["request"]["settings"])
    expected = data["expected"]
    assert expected["status"]
    assert expected["source"]
    assert isinstance(expected.get("requires_best_action"), bool)
    if data.get("setup_solution"):
        if data["setup_solution"].get("situation"):
            PokerSituation.model_validate(data["setup_solution"]["situation"])
        DecisionAnalysis.model_validate(_analysis_payload(data["setup_solution"]))


def _seed_solution_if_needed(data: dict):
    setup = data.get("setup_solution")
    if not setup:
        return
    situation = PokerSituation.model_validate(setup.get("situation") or data["request"]["situation"])
    settings = SolverSettings.model_validate(data["request"]["settings"])
    request = data["request"]
    analysis = DecisionAnalysis.model_validate(_analysis_payload(setup))
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(
            db,
            settings,
            request.get("config_name") or "advice_smoke",
            request.get("solver_kind") or "texas_solver",
            request.get("solver_version"),
        )
        create_or_update_solution_record(db, spot.spot_id, config.config_id, analysis)


def _analysis_payload(setup: dict) -> dict:
    return {key: value for key, value in setup.items() if key != "situation"}
