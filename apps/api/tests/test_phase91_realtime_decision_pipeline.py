from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import capture_sessions
from app.core.capture_sessions import capture_session_manager, run_capture_session_tick
from app.main import app


client = TestClient(app)


def _config(tmp_path: Path, with_cards: bool = True):
    regions = []
    if with_cards:
        regions.extend(
            [
                {"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 80, "height": 80, "card_hint": ["Ah", "Kh"], "expected_card_count": 2},
                {"id": "board", "kind": "cards", "left": 80, "top": 0, "width": 120, "height": 80, "card_hint": ["As", "7d", "2c"], "expected_card_count": 3},
            ]
        )
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "phase91",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase91_test",
        "regions": regions,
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
    path = tmp_path / "phase91_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _advisor(situation, config):
    return {
        "status": "fallback",
        "source": "mock_fallback",
        "confidence": 0.42,
        "confidence_level": "low",
        "best_action": {
            "action_type": "call",
            "label": "Call",
            "amount": 2,
            "ev_bb": 0.8,
            "ev_delta_from_best": 0,
            "frequency_percent": 65,
            "profitability_percent": 58,
            "verdict": "plus_ev",
            "is_best": True,
            "is_plus_ev": True,
            "is_minus_ev": False,
        },
        "actions": [],
        "normalized_spot": {},
        "warnings": ["fallback"],
        "explanation": "test advisor",
        "answer": {"status": "fallback", "source": "mock_fallback", "message": "test"},
    }


def test_realtime_tick_parses_and_recommends(tmp_path):
    screenshot = _screenshot(tmp_path)

    result = run_capture_session_tick(
        _config(tmp_path),
        session_id="phase91",
        auto_ocr=False,
        auto_recognize_cards=True,
        screenshot_provider=lambda config, source_ref: screenshot,
        decision_advisor=_advisor,
    )

    assert result["parse_result"]["valid"] is True
    assert result["decision_status"] == "recommended"
    assert result["advisor_response"]["best_action"]["action_type"] == "call"
    assert result["missing_fields"] == []


def test_realtime_tick_needs_review_without_cards(tmp_path):
    screenshot = _screenshot(tmp_path)

    result = run_capture_session_tick(
        _config(tmp_path, with_cards=False),
        session_id="phase91",
        auto_ocr=False,
        auto_recognize_cards=True,
        screenshot_provider=lambda config, source_ref: screenshot,
        decision_advisor=_advisor,
    )

    assert result["decision_status"] == "needs_review"
    assert "hero_cards" in result["missing_fields"]
    assert result["advisor_response"] is None


def test_manual_tick_endpoint_updates_last_tick(monkeypatch, tmp_path):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    capture_session_manager.stop_all()
    try:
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
        assert tick.json()["decision_status"] in {"recommended", "needs_review"}

        detail = client.get(f"/capture/sessions/{session_id}")
        assert detail.status_code == 200
        assert detail.json()["tick_count"] == 1
        assert detail.json()["last_tick"]["source_ref"] == tick.json()["source_ref"]
    finally:
        capture_session_manager.stop_all()
