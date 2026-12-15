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
        "table_id": "phase92",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase92_test",
        "regions": [
            {"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 80, "height": 80, "card_hint": ["Ah", "Kh"], "expected_card_count": 2},
            {"id": "board", "kind": "cards", "left": 80, "top": 0, "width": 120, "height": 80, "card_hint": ["As", "7d", "2c"], "expected_card_count": 3},
        ],
        "interval_ms": 3000,
        "auto_send": False,
        "actor": "tester",
        "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0}},
        "defaults": {
            "hero_position": "BTN",
            "villain_position": "BB",
            "hero_stack": 40,
            "villain_stack": 38,
            "pot_size": 6,
            "to_call": 2,
            "street": "flop",
            "big_blind": 1,
            "small_blind": 0.5,
        },
        "decision": {"allow_mock_fallback": True, "auto_queue": False},
    }


def _screenshot(tmp_path: Path) -> Path:
    Image = pytest.importorskip("PIL.Image")
    path = tmp_path / "phase92_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _run_recorded_tick(monkeypatch, tmp_path):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    started = client.post(
        "/capture/sessions/start",
        json={
            "config": _config(tmp_path),
            "interval_ms": 1000,
            "auto_ocr": False,
            "auto_recognize_cards": True,
            "auto_send_inbox": False,
        },
    )
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    tick = client.post(f"/capture/sessions/{session_id}/tick")
    assert tick.status_code == 200
    return session_id, tick.json()["source_ref"]


def test_capture_tick_history_detail_and_review(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        session_id, source_ref = _run_recorded_tick(monkeypatch, tmp_path)

        history = client.get(f"/capture/sessions/{session_id}/ticks")
        assert history.status_code == 200
        assert any(item["source_ref"] == source_ref for item in history.json()["items"])

        detail = client.get(f"/capture/ticks/{source_ref}")
        assert detail.status_code == 200
        assert detail.json()["tick"]["source_ref"] == source_ref
        assert detail.json()["review_status"] == "new"

        reviewed = client.post(
            f"/capture/ticks/{source_ref}/review",
            json={"review_status": "accepted", "notes": "looks good", "actor": "tester"},
        )
        assert reviewed.status_code == 200
        assert reviewed.json()["review_status"] == "accepted"

        detail_after = client.get(f"/capture/ticks/{source_ref}")
        assert detail_after.json()["review_status"] == "accepted"
        assert detail_after.json()["review_notes"] == "looks good"
    finally:
        capture_session_manager.stop_all()


def test_capture_tick_history_filters(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        _, source_ref = _run_recorded_tick(monkeypatch, tmp_path)
        filtered = client.get("/capture/ticks?decision_status=recommended")
        assert filtered.status_code == 200
        assert any(item["source_ref"] == source_ref for item in filtered.json()["items"])

        needs_review = client.get("/capture/ticks?needs_review=true")
        assert needs_review.status_code == 200
        assert "review_count" in needs_review.json()
    finally:
        capture_session_manager.stop_all()
