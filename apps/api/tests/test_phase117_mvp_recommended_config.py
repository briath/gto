from fastapi.testclient import TestClient

from app.db.repositories import create_or_get_solver_config_version
from app.db.session import SessionLocal
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _create_config(name: str, solver_kind: str, iteration: int = 117, solver_version: str = None) -> str:
    with SessionLocal() as db:
        config = create_or_get_solver_config_version(
            db,
            SolverSettings(max_iteration=iteration),
            name,
            solver_kind,
            solver_version,
        )
        return config.config_id


def test_mvp_recommended_config_reports_missing_config():
    response = client.get("/mvp/recommended-config")

    assert response.status_code == 200
    body = response.json()
    assert body["config_id"] is None
    assert body["needs_config"] is True
    assert body["available_count"] == 0
    assert body["is_real"] is False
    assert body["warnings"]


def test_mvp_recommended_config_allows_demo_pipeline_fallback():
    config_id = _create_config("phase117-demo", "fake_external_solver")

    response = client.get("/mvp/recommended-config")

    assert response.status_code == 200
    body = response.json()
    assert body["config_id"] == config_id
    assert body["solver_kind"] == "fake_external_solver"
    assert body["is_demo"] is True
    assert body["is_real"] is False
    assert body["needs_config"] is False
    assert any("pipeline" in warning for warning in body["warnings"])


def test_mvp_recommended_config_prefers_texas_solver():
    config_id = _create_config("phase117-texas", "texas_solver", solver_version="test")

    response = client.get("/mvp/recommended-config")

    assert response.status_code == 200
    body = response.json()
    assert body["config_id"] == config_id
    assert body["solver_kind"] == "texas_solver"
    assert body["solver_version"] == "test"
    assert body["is_real"] is True
    assert body["is_demo"] is False
    assert body["warnings"] == []


def test_mvp_recommended_config_prefers_real_over_demo():
    _create_config("phase117-demo", "fake_external_solver", iteration=117)
    real_config_id = _create_config("phase117-real", "postflop_solver", iteration=118)

    response = client.get("/mvp/recommended-config")

    assert response.status_code == 200
    body = response.json()
    assert body["config_id"] == real_config_id
    assert body["solver_kind"] == "postflop_solver"
    assert body["is_real"] is True
    assert body["available_count"] == 2


def test_mvp_recommended_config_prefers_texas_solver_over_other_real():
    _create_config("phase117-real", "postflop_solver", iteration=117)
    texas_config_id = _create_config("phase117-texas", "texas_solver", iteration=118)

    response = client.get("/mvp/recommended-config")

    assert response.status_code == 200
    body = response.json()
    assert body["config_id"] == texas_config_id
    assert body["solver_kind"] == "texas_solver"
