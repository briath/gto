from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.core import capture_calibration
from app.main import app


client = TestClient(app)


def _config():
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "table_test",
        "region": {"left": 0, "top": 0, "width": 100, "height": 100},
        "captures_dir": "captures",
        "region_profile": "test_profile",
        "regions": [{"id": "pot", "kind": "text", "left": 0, "top": 0, "width": 20, "height": 10, "ocr": {"enabled": False}}],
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


def test_capture_config_read_and_save(monkeypatch, tmp_path):
    saved_path = tmp_path / "capture.local.json"
    saved = {}

    monkeypatch.setattr(main_module, "load_capture_config", lambda: (_config(), saved_path, False))

    def fake_save(payload):
        saved.update(payload)
        return saved_path

    monkeypatch.setattr(main_module, "save_capture_config", fake_save)

    read_response = client.get("/capture/config")
    assert read_response.status_code == 200
    assert read_response.json()["config"]["region_profile"] == "test_profile"
    assert read_response.json()["using_example"] is True

    payload = _config()
    payload["region_profile"] = "saved_profile"
    save_response = client.put("/capture/config", json=payload)
    assert save_response.status_code == 200
    assert save_response.json()["config"]["region_profile"] == "saved_profile"
    assert saved["region_profile"] == "saved_profile"


def test_capture_screenshot_list(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "list_capture_screenshots",
        lambda limit=20: [{"name": "shot.png", "path": "captures/shot.png", "created_at": "2026-05-21T12:00:00", "size_bytes": 12}],
    )

    response = client.get("/capture/screenshots")

    assert response.status_code == 200
    assert response.json()["total_count"] == 1
    assert response.json()["items"][0]["name"] == "shot.png"


def test_capture_screenshot_file_rejects_path_escape(monkeypatch):
    def fake_resolve(filename):
        raise ValueError("Invalid screenshot filename")

    monkeypatch.setattr(main_module, "resolve_capture_screenshot", fake_resolve)

    response = client.get("/capture/screenshots/bad:name.png")

    assert response.status_code == 400


def test_capture_screenshot_file_returns_file(monkeypatch, tmp_path):
    image = tmp_path / "shot.png"
    image.write_bytes(b"fake")
    monkeypatch.setattr(main_module, "resolve_capture_screenshot", lambda filename: image)

    response = client.get("/capture/screenshots/shot.png")

    assert response.status_code == 200
    assert response.content == b"fake"


def test_capture_test_regions_endpoint(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "test_capture_regions",
        lambda screenshot_filename, config, regions, run_ocr: {
            "screenshot": "captures/shot.png",
            "regions": [
                {
                    "region_id": "pot",
                    "region_kind": "text",
                    "crop_path": "captures/shot__pot.png",
                    "text": "",
                    "provider": "none",
                    "confidence": 0.0,
                    "warnings": [],
                }
            ],
            "artifacts": [{"kind": "region_capture", "region_id": "pot", "path": "captures/shot__pot.png"}],
        },
    )

    response = client.post(
        "/capture/test-regions",
        json={"screenshot_filename": "shot.png", "config": _config(), "regions": _config()["regions"], "run_ocr": False},
    )

    assert response.status_code == 200
    assert response.json()["regions"][0]["region_id"] == "pot"
    assert response.json()["artifacts"][0]["kind"] == "region_capture"


def test_core_region_test_creates_crop_and_summary(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    screenshot = tmp_path / "shot.png"
    Image.new("RGB", (100, 100), "white").save(screenshot)
    config = _config()
    config["captures_dir"] = str(tmp_path)

    result = capture_calibration.test_capture_regions("shot.png", config, config["regions"], run_ocr=False)

    assert result["regions"][0]["crop_path"].endswith("shot__pot.png")
    assert (tmp_path / "shot__pot.png").exists()
    assert result["artifacts"][-1]["kind"] == "region_summary"


def test_core_region_test_can_run_single_selected_region(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    screenshot = tmp_path / "shot.png"
    Image.new("RGB", (120, 80), "white").save(screenshot)
    config = _config()
    config["captures_dir"] = str(tmp_path)
    config["regions"] = [
        {"id": "pot", "kind": "text", "left": 0, "top": 0, "width": 20, "height": 10, "ocr": {"enabled": False}},
        {"id": "board", "kind": "cards", "left": 20, "top": 20, "width": 40, "height": 20, "ocr": {"enabled": False}},
    ]

    result = capture_calibration.test_capture_regions("shot.png", config, [config["regions"][1]], run_ocr=False)

    assert len(result["regions"]) == 1
    assert result["regions"][0]["region_id"] == "board"
    assert (tmp_path / "shot__board.png").exists()
    assert not (tmp_path / "shot__pot.png").exists()
