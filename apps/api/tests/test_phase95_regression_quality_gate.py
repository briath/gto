from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import capture_sessions
from app.core.capture_sessions import capture_session_manager
from app.main import app


client = TestClient(app)


def _config(tmp_path: Path, with_cards: bool = False):
    regions = []
    if with_cards:
        regions = [{"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 80, "height": 80, "card_hint": ["Ah", "Kh"], "expected_card_count": 2}]
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "phase95",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase95_test",
        "regions": regions,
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
    path = tmp_path / "phase95_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _tick(monkeypatch, tmp_path, with_cards=False):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    started = client.post("/capture/sessions/start", json={"config": _config(tmp_path, with_cards), "interval_ms": 1000, "auto_ocr": False, "auto_recognize_cards": True, "auto_send_inbox": False})
    assert started.status_code == 200
    tick = client.post(f"/capture/sessions/{started.json()['session_id']}/tick")
    assert tick.status_code == 200
    return tick.json()["source_ref"]


def test_regression_inventory_gate_and_failures(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        source_ref = _tick(monkeypatch, tmp_path)
        corrected_text = "Hero BTN. Villain BB. Hero stack 40bb. Villain stack 38bb. Pot 6bb. To call 2bb. Big blind 1. Hero cards Ah Kh. Board As 7d 2c."
        review = client.post(f"/capture/ticks/{source_ref}/review", json={"review_status": "needs_parser_fix", "corrected_text": corrected_text, "quality_label": "parser_gap", "actor": "tester"})
        assert review.status_code == 200
        created = client.post(f"/capture/ticks/{source_ref}/regression-case", json={"case_type": "parser_regression", "tags": ["phase95"], "actor": "tester"})
        assert created.status_code == 200

        batch = client.post("/capture/regression-cases/run", json={"tag": "phase95", "limit": 10})
        assert batch.status_code == 200
        assert batch.json()["total"] >= 1

        inventory = client.get("/capture/regression-inventory")
        assert inventory.status_code == 200
        assert inventory.json()["total_cases"] >= 1
        assert "parser_regression" in inventory.json()["cases_by_type"]

        gate = client.get("/capture/regression-quality-gate")
        assert gate.status_code == 200
        assert gate.json()["status"] in {"pass", "warning", "fail"}
        assert gate.json()["checks"]

        failing_ref = _tick(monkeypatch, tmp_path / "fail")
        failing_case = client.post(f"/capture/ticks/{failing_ref}/regression-case", json={"case_type": "card_regression", "tags": ["phase95_fail"], "actor": "tester"})
        assert failing_case.status_code == 200
        failed_run = client.post(f"/capture/regression-cases/{failing_case.json()['case_id']}/run")
        assert failed_run.status_code == 200
        assert failed_run.json()["passed"] is False

        failures = client.get("/capture/regression-failures")
        assert failures.status_code == 200
        assert any(item["case_id"] == failing_case.json()["case_id"] for item in failures.json()["items"])
    finally:
        capture_session_manager.stop_all()
