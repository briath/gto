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
        "region": {"left": 0, "top": 0, "width": 100, "height": 80},
        "captures_dir": str(tmp_path),
        "region_profile": "test_profile",
        "regions": [{"id": "hero_cards", "kind": "cards", "left": 0, "top": 0, "width": 100, "height": 80, "expected_card_count": 1}],
        "interval_ms": 3000,
        "auto_send": False,
        "actor": "tester",
        "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0}},
        "defaults": {},
    }


def _screenshot(tmp_path: Path):
    Image = pytest.importorskip("PIL.Image")
    screenshot = tmp_path / "shot.png"
    image = Image.new("L", (100, 80), 255)
    for x in range(4, 24):
        image.putpixel((x, 6), 0)
        image.putpixel((x, 26), 0)
    image.save(screenshot)
    return screenshot


def test_save_rank_template_from_screenshot(tmp_path, monkeypatch):
    _screenshot(tmp_path)
    template_root = tmp_path / "templates"
    monkeypatch.setattr(card_recognition, "DEFAULT_TEMPLATE_DIR", template_root)

    result = card_recognition.save_card_template(
        "shot.png",
        _config(tmp_path),
        _config(tmp_path)["regions"][0],
        0,
        "rank",
        "A",
        {"left": 0.04, "top": 0.04, "width": 0.24, "height": 0.24},
    )

    assert result["template_type"] == "rank"
    assert result["template_key"] == "A"
    assert (template_root / "ranks" / "A.png").exists()


def test_save_suit_template_and_list_templates(tmp_path, monkeypatch):
    _screenshot(tmp_path)
    template_root = tmp_path / "templates"
    monkeypatch.setattr(card_recognition, "DEFAULT_TEMPLATE_DIR", template_root)

    card_recognition.save_card_template(
        "shot.png",
        _config(tmp_path),
        _config(tmp_path)["regions"][0],
        0,
        "suit",
        "h",
        {"left": 0.04, "top": 0.25, "width": 0.24, "height": 0.24},
    )
    listed = card_recognition.list_card_templates()

    assert listed["suits"][0]["key"] == "h"
    assert listed["suits"][0]["width"] > 0


def test_invalid_template_key_and_type_rejected(tmp_path, monkeypatch):
    _screenshot(tmp_path)
    template_root = tmp_path / "templates"
    monkeypatch.setattr(card_recognition, "DEFAULT_TEMPLATE_DIR", template_root)

    with pytest.raises(ValueError, match="rank template_key"):
        card_recognition.save_card_template("shot.png", _config(tmp_path), _config(tmp_path)["regions"][0], 0, "rank", "Z", {"left": 0, "top": 0, "width": 0.1, "height": 0.1})
    with pytest.raises(ValueError, match="template_type"):
        card_recognition.save_card_template("shot.png", _config(tmp_path), _config(tmp_path)["regions"][0], 0, "bad", "A", {"left": 0, "top": 0, "width": 0.1, "height": 0.1})


def test_template_dir_path_traversal_rejected(tmp_path, monkeypatch):
    _screenshot(tmp_path)
    template_root = tmp_path / "templates"
    monkeypatch.setattr(card_recognition, "DEFAULT_TEMPLATE_DIR", template_root)

    with pytest.raises(ValueError, match="template_dir"):
        card_recognition.save_card_template("shot.png", _config(tmp_path), _config(tmp_path)["regions"][0], 0, "rank", "A", {"left": 0, "top": 0, "width": 0.1, "height": 0.1}, str(tmp_path / "outside"))


def test_save_template_clears_template_cache(tmp_path, monkeypatch):
    _screenshot(tmp_path)
    template_root = tmp_path / "templates"
    monkeypatch.setattr(card_recognition, "DEFAULT_TEMPLATE_DIR", template_root)
    card_recognition.load_card_templates.cache_clear()
    assert card_recognition.load_card_templates(str(template_root))["ranks"] == {}

    card_recognition.save_card_template("shot.png", _config(tmp_path), _config(tmp_path)["regions"][0], 0, "rank", "A", {"left": 0, "top": 0, "width": 0.24, "height": 0.24})

    assert "A" in card_recognition.load_card_templates(str(template_root))["ranks"]


def test_save_template_endpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(
        main_module,
        "save_card_template",
        lambda screenshot_filename, config, region, segment_index, template_type, template_key, roi, template_dir=None: {
            "template_type": template_type,
            "template_key": template_key,
            "path": "assets/card_templates/ranks/A.png",
            "width": 12,
            "height": 12,
            "segment_index": segment_index,
            "roi": roi,
            "warnings": [],
        },
    )

    response = client.post(
        "/capture/card-templates",
        json={
            "screenshot_filename": "shot.png",
            "config": _config(tmp_path),
            "region": _config(tmp_path)["regions"][0],
            "segment_index": 0,
            "template_type": "rank",
            "template_key": "A",
            "roi": {"left": 0.04, "top": 0.04, "width": 0.24, "height": 0.24},
        },
    )

    assert response.status_code == 200
    assert response.json()["template_key"] == "A"
