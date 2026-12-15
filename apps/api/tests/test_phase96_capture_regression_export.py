from pathlib import Path
import shutil

import pytest
from fastapi.testclient import TestClient

from app.core import capture_sessions
from app.core.capture_sessions import capture_session_manager
from app.main import app
from scripts import export_capture_regression_cases


client = TestClient(app)


def _config(tmp_path: Path):
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "phase96",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase96_test",
        "regions": [],
        "interval_ms": 3000,
        "auto_send": False,
        "actor": "tester",
        "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0}},
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "hero_stack": 40, "villain_stack": 38, "pot_size": 6, "to_call": 2, "street": "flop", "big_blind": 1, "small_blind": 0.5},
        "decision": {"allow_mock_fallback": True, "auto_queue": False},
    }


def _screenshot(tmp_path: Path) -> Path:
    Image = pytest.importorskip("PIL.Image")
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "phase96_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _case(monkeypatch, tmp_path):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    started = client.post("/capture/sessions/start", json={"config": _config(tmp_path), "interval_ms": 1000, "auto_ocr": False, "auto_recognize_cards": True, "auto_send_inbox": False})
    assert started.status_code == 200
    tick = client.post(f"/capture/sessions/{started.json()['session_id']}/tick")
    assert tick.status_code == 200
    source_ref = tick.json()["source_ref"]
    corrected_text = "Hero BTN. Villain BB. Hero stack 40bb. Villain stack 38bb. Pot 6bb. To call 2bb. Big blind 1. Hero cards Ah Kh. Board As 7d 2c."
    review = client.post(f"/capture/ticks/{source_ref}/review", json={"review_status": "needs_parser_fix", "corrected_text": corrected_text, "quality_label": "parser_gap", "actor": "tester"})
    assert review.status_code == 200
    created = client.post(f"/capture/ticks/{source_ref}/regression-case", json={"case_type": "parser_regression", "tags": ["phase96"], "actor": "tester"})
    assert created.status_code == 200
    return created.json()["case_id"]


def test_export_regression_cases_endpoint(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        case_id = _case(monkeypatch, tmp_path)
        target = tmp_path / "fixtures"
        exported = client.post(
            "/capture/regression-cases/export",
            json={"tag": "phase96", "limit": 10, "overwrite": False, "target_dir": str(target)},
        )
        assert exported.status_code == 400

        project_target = f"apps/api/tests/fixtures/capture_regression_phase96_{case_id}"
        exported = client.post(
            "/capture/regression-cases/export",
            json={"tag": "phase96", "limit": 10, "overwrite": False, "target_dir": project_target},
        )
        assert exported.status_code == 200
        assert exported.json()["exported_count"] >= 1

        skipped = client.post(
            "/capture/regression-cases/export",
            json={"tag": "phase96", "limit": 10, "overwrite": False, "target_dir": project_target},
        )
        assert skipped.status_code == 200
        assert skipped.json()["skipped_count"] >= 1

        overwritten = client.post(
            "/capture/regression-cases/export",
            json={"tag": "phase96", "limit": 10, "overwrite": True, "target_dir": project_target},
        )
        assert overwritten.status_code == 200
        assert overwritten.json()["exported_count"] >= 1
    finally:
        shutil.rmtree(Path(__file__).resolve().parents[3] / project_target, ignore_errors=True) if "project_target" in locals() else None
        capture_session_manager.stop_all()


def test_export_script_imports_and_parses_args(monkeypatch):
    monkeypatch.setattr("sys.argv", ["export_capture_regression_cases.py", "--limit", "5", "--overwrite"])
    args = export_capture_regression_cases.parse_args()
    assert args.limit == 5
    assert args.overwrite is True
