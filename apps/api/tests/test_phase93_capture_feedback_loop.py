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
        regions = [
            {"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 80, "height": 80, "card_hint": ["Ah", "Kh"], "expected_card_count": 2},
            {"id": "board", "kind": "cards", "left": 80, "top": 0, "width": 120, "height": 80, "card_hint": ["As", "7d", "2c"], "expected_card_count": 3},
        ]
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "phase93",
        "region": {"left": 0, "top": 0, "width": 240, "height": 140},
        "captures_dir": str(tmp_path),
        "region_profile": "phase93_test",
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
    path = tmp_path / "phase93_shot.png"
    Image.new("RGB", (240, 140), "white").save(path)
    return path


def _run_tick(monkeypatch, tmp_path):
    screenshot = _screenshot(tmp_path)
    monkeypatch.setattr(capture_sessions, "capture_screenshot", lambda config, source_ref: screenshot)
    started = client.post(
        "/capture/sessions/start",
        json={"config": _config(tmp_path), "interval_ms": 1000, "auto_ocr": False, "auto_recognize_cards": True, "auto_send_inbox": False},
    )
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    tick = client.post(f"/capture/sessions/{session_id}/tick")
    assert tick.status_code == 200
    return tick.json()["source_ref"]


def test_replay_correction_and_feedback_task(monkeypatch, tmp_path):
    capture_session_manager.stop_all()
    try:
        source_ref = _run_tick(monkeypatch, tmp_path)
        corrected_text = "Hero BTN. Villain BB. Hero stack 40bb. Villain stack 38bb. Pot 6bb. To call 2bb. Big blind 1. Hero cards Ah Kh. Board As 7d 2c."
        review = client.post(
            f"/capture/ticks/{source_ref}/review",
            json={
                "review_status": "needs_parser_fix",
                "corrected_text": corrected_text,
                "quality_label": "parser_gap",
                "expected_best_action": "call",
                "actor": "tester",
            },
        )
        assert review.status_code == 200

        replay = client.post(f"/capture/ticks/{source_ref}/replay-correction")
        assert replay.status_code == 200
        body = replay.json()
        assert body["diff"]["corrected_valid"] is True
        assert "hero_cards" in body["diff"]["missing_fields_removed"]
        assert body["diff"]["improvement_score"] > 0

        task = client.post(f"/capture/ticks/{source_ref}/feedback-task", json={"priority": 70, "actor": "tester"})
        assert task.status_code == 200
        assert task.json()["task_type"] == "parser_rule_needed"
        task_id = task.json()["task_id"]

        listed = client.get("/capture/feedback-tasks?status=open")
        assert listed.status_code == 200
        assert any(item["task_id"] == task_id for item in listed.json()["items"])

        updated = client.post(f"/capture/feedback-tasks/{task_id}/status", json={"status": "done", "notes": "fixed", "actor": "tester"})
        assert updated.status_code == 200
        assert updated.json()["status"] == "done"
    finally:
        capture_session_manager.stop_all()
