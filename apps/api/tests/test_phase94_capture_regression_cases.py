from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import capture_sessions
from app.core.capture_sessions import capture_session_manager
from app.main import app


client = TestClient(app)


def _config(tmp_path: Path):
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "phase94",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase94_test",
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
    path = tmp_path / "phase94_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _source_ref(monkeypatch, tmp_path):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    started = client.post("/capture/sessions/start", json={"config": _config(tmp_path), "interval_ms": 1000, "auto_ocr": False, "auto_recognize_cards": True, "auto_send_inbox": False})
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    tick = client.post(f"/capture/sessions/{session_id}/tick")
    assert tick.status_code == 200
    return tick.json()["source_ref"]


def test_create_list_run_and_batch_regression_case(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        source_ref = _source_ref(monkeypatch, tmp_path)
        corrected_text = "Hero BTN. Villain BB. Hero stack 40bb. Villain stack 38bb. Pot 6bb. To call 2bb. Big blind 1. Hero cards Ah Kh. Board As 7d 2c."
        review = client.post(
            f"/capture/ticks/{source_ref}/review",
            json={"review_status": "needs_parser_fix", "corrected_text": corrected_text, "quality_label": "parser_gap", "actor": "tester"},
        )
        assert review.status_code == 200

        created = client.post(f"/capture/ticks/{source_ref}/regression-case", json={"case_type": "parser_regression", "tags": ["phase94"], "actor": "tester"})
        assert created.status_code == 200
        case_id = created.json()["case_id"]

        listed = client.get("/capture/regression-cases?tag=phase94")
        assert listed.status_code == 200
        assert any(item["case_id"] == case_id for item in listed.json()["items"])

        run = client.post(f"/capture/regression-cases/{case_id}/run")
        assert run.status_code == 200
        assert run.json()["passed"] is True
        assert run.json()["checks"]

        batch = client.post("/capture/regression-cases/run", json={"tag": "phase94", "limit": 10})
        assert batch.status_code == 200
        assert batch.json()["total"] >= 1
        assert batch.json()["passed"] >= 1
        assert batch.json()["pass_rate"] > 0
    finally:
        capture_session_manager.stop_all()
