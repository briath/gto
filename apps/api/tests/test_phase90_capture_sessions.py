from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.capture_sessions import capture_session_manager, run_capture_session_tick
from app.main import app


client = TestClient(app)


def _config(tmp_path: Path):
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "table_test",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase90_test",
        "regions": [
            {"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 80, "height": 80, "card_hint": ["Ah", "Kh"], "expected_card_count": 2},
            {"id": "board", "kind": "cards", "left": 80, "top": 0, "width": 120, "height": 80, "card_hint": ["As", "7d", "2c"], "expected_card_count": 3},
            {"id": "pot", "kind": "text", "left": 0, "top": 90, "width": 80, "height": 30, "ocr": {"enabled": False}},
        ],
        "interval_ms": 3000,
        "auto_send": False,
        "actor": "tester",
        "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0}},
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
    }


def _screenshot(tmp_path: Path) -> Path:
    Image = pytest.importorskip("PIL.Image")
    path = tmp_path / "phase90_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def test_capture_session_tick_builds_realtime_text_from_card_regions(tmp_path):
    screenshot = _screenshot(tmp_path)

    result = run_capture_session_tick(
        _config(tmp_path),
        session_id="phase90",
        auto_ocr=True,
        auto_recognize_cards=True,
        screenshot_provider=lambda config, source_ref: screenshot,
    )

    assert result["session_id"] == "phase90"
    assert "Hero cards Ah Kh." in result["text"]
    assert "Board As 7d 2c." in result["text"]
    assert result["card_regions"][0]["region_id"] == "hero_cards"
    assert result["artifacts"]


def test_capture_session_tick_can_send_to_inbox_callback(tmp_path):
    screenshot = _screenshot(tmp_path)
    calls = []

    result = run_capture_session_tick(
        _config(tmp_path),
        session_id="phase90",
        auto_ocr=False,
        auto_recognize_cards=True,
        auto_send_inbox=True,
        screenshot_provider=lambda config, source_ref: screenshot,
        inbox_sender=lambda text, source_ref, artifacts, config, source: calls.append((text, source_ref, source)) or 77,
    )

    assert result["inbox_id"] == 77
    assert calls[0][2] == "screen_capture_local"
    assert "Hero cards" in calls[0][0]


def test_capture_session_endpoints_start_list_stop(tmp_path):
    capture_session_manager.stop_all()
    try:
        response = client.post(
            "/capture/sessions/start",
            json={
                "config": _config(tmp_path),
                "interval_ms": 1000,
                "auto_ocr": False,
                "auto_recognize_cards": False,
                "auto_send_inbox": False,
            },
        )
        assert response.status_code == 200
        session_id = response.json()["session_id"]
        assert response.json()["status"] == "running"

        listed = client.get("/capture/sessions")
        assert listed.status_code == 200
        assert any(item["session_id"] == session_id for item in listed.json()["sessions"])

        last_tick = client.get(f"/capture/sessions/{session_id}/last-tick")
        assert last_tick.status_code == 200
        assert last_tick.json() is None

        stopped = client.post(f"/capture/sessions/{session_id}/stop")
        assert stopped.status_code == 200
        assert stopped.json()["status"] == "stopped"
    finally:
        capture_session_manager.stop_all()
