from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.core import card_recognition
from app.main import app


client = TestClient(app)


def _config(tmp_path: Path):
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "table_test",
        "region": {"left": 0, "top": 0, "width": 120, "height": 80},
        "captures_dir": str(tmp_path),
        "region_profile": "test_profile",
        "regions": [
            {"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 40, "height": 20, "card_hint": ["Ah", "Kh"]},
            {"id": "pot", "kind": "text", "left": 40, "top": 0, "width": 20, "height": 10, "ocr": {"enabled": False}},
        ],
        "interval_ms": 3000,
        "auto_send": False,
        "actor": "tester",
        "ocr": {
            "enabled": False,
            "provider": "tesseract",
            "tesseract_cmd": "",
            "lang": "eng",
            "min_confidence": 45,
            "save_debug": True,
            "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0},
        },
        "defaults": {"hero_position": "BTN", "villain_position": "BB"},
    }


def _screenshot(tmp_path: Path):
    Image = pytest.importorskip("PIL.Image")
    screenshot = tmp_path / "shot.png"
    Image.new("RGB", (120, 80), "white").save(screenshot)
    return screenshot


def test_recognizer_returns_manual_card_hint(tmp_path):
    screenshot = _screenshot(tmp_path)
    crop = tmp_path / "hero.png"
    crop.write_bytes(screenshot.read_bytes())

    result = card_recognition.recognize_cards_from_crop(crop, {"id": "hero_cards", "kind": "cards", "card_hint": ["Ah", "Kh"]})

    assert result["cards"] == ["Ah", "Kh"]
    assert result["confidence"] == 1.0
    assert result["method"] == "template_missing_fallback_hint"
    assert result["warnings"]


def test_recognizer_warns_without_card_hint(tmp_path):
    screenshot = _screenshot(tmp_path)

    result = card_recognition.recognize_cards_from_crop(screenshot, {"id": "board", "kind": "cards"})

    assert result["cards"] == []
    assert result["confidence"] == 0.0
    assert result["method"] == "template_stub"
    assert result["warnings"]


def test_recognizer_ignores_invalid_card_hint(tmp_path):
    screenshot = _screenshot(tmp_path)

    result = card_recognition.recognize_cards_from_crop(screenshot, {"id": "hero_cards", "kind": "cards", "card_hint": ["Ah", "ZZ"]})

    assert result["cards"] == ["Ah"]
    assert "Invalid card hint" in result["warnings"][0]


def test_card_segmentation_uses_expected_count(tmp_path):
    screenshot = _screenshot(tmp_path)

    segments = card_recognition.segment_card_region(screenshot, {"id": "board", "kind": "cards", "expected_card_count": 3})

    assert len(segments) == 3
    assert segments[0]["width"] == 40


def test_template_matching_identifies_synthetic_card(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    template_dir = tmp_path / "templates"
    (template_dir / "ranks").mkdir(parents=True)
    (template_dir / "suits").mkdir(parents=True)
    rank = Image.new("L", (24, 24), 255)
    suit = Image.new("L", (24, 24), 255)
    for x in range(4, 20):
        rank.putpixel((x, 6), 0)
        suit.putpixel((x, 18), 0)
    rank.save(template_dir / "ranks" / "A.png")
    suit.save(template_dir / "suits" / "h.png")
    crop = Image.new("L", (100, 100), 255)
    crop.paste(rank, (4, 4))
    crop.paste(suit, (4, 25))
    crop_path = tmp_path / "hero.png"
    crop.save(crop_path)

    card_recognition.load_card_templates.cache_clear()
    result = card_recognition.recognize_cards_from_crop(
        crop_path,
        {
            "id": "hero_cards",
            "kind": "cards",
            "expected_card_count": 1,
            "template_dir": str(template_dir),
            "template_threshold": 0.9,
            "rank_roi": {"left": 0.04, "top": 0.04, "width": 0.24, "height": 0.24},
            "suit_roi": {"left": 0.04, "top": 0.25, "width": 0.24, "height": 0.24},
        },
    )

    assert result["cards"] == ["Ah"]
    assert result["method"] == "template_match"
    assert result["confidence"] >= 0.9
    assert result["debug"]["fallback_used"] is False


def test_recognize_card_regions_creates_artifacts(tmp_path):
    _screenshot(tmp_path)
    config = _config(tmp_path)

    result = card_recognition.recognize_card_regions("shot.png", config, config["regions"])

    assert len(result["regions"]) == 1
    assert result["regions"][0]["cards"] == ["Ah", "Kh"]
    assert result["artifacts"][0]["kind"] == "card_region_capture"
    assert result["artifacts"][1]["kind"] == "card_recognition_result"
    assert (tmp_path / "shot__hero_cards.png").exists()


def test_recognize_cards_endpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(
        main_module,
        "recognize_card_regions",
        lambda screenshot_filename, config, regions, expected_cards_by_region: {
            "screenshot": "captures/shot.png",
            "regions": [
                {
                    "region_id": "hero_cards",
                    "region_kind": "cards",
                    "cards": ["Ah", "Kh"],
                    "confidence": 1.0,
                    "method": "manual_hint",
                    "warnings": [],
                    "crop_path": "captures/shot__hero_cards.png",
                    "debug": {},
                }
            ],
            "artifacts": [{"kind": "card_recognition_result", "region_id": "hero_cards", "cards": ["Ah", "Kh"]}],
        },
    )

    response = client.post(
        "/capture/recognize-cards",
        json={"screenshot_filename": "shot.png", "config": _config(tmp_path), "regions": [_config(tmp_path)["regions"][0]]},
    )

    assert response.status_code == 200
    assert response.json()["regions"][0]["cards"] == ["Ah", "Kh"]


def test_recognize_cards_endpoint_rejects_invalid_hint(tmp_path):
    payload = _config(tmp_path)
    payload["regions"][0]["card_hint"] = ["ZZ"]

    response = client.post(
        "/capture/recognize-cards",
        json={"screenshot_filename": "shot.png", "config": payload, "regions": [payload["regions"][0]]},
    )

    assert response.status_code == 422
