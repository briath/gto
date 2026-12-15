from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from test_phase82_capture_artifacts import _script_module


client = TestClient(app)


def test_crop_region_saves_expected_image_size(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    module = _script_module()
    image_path = tmp_path / "screen.png"
    Image.new("RGB", (100, 100), "white").save(image_path)

    cropped = module.crop_region(
        image_path,
        {"id": "hero cards", "left": 10, "top": 20, "width": 30, "height": 40},
        "ref",
        tmp_path,
    )

    assert cropped.name == "ref__hero_cards.png"
    with Image.open(cropped) as image:
        assert image.size == (30, 40)


def test_capture_regions_adds_capture_and_summary_without_ocr(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    module = _script_module()
    screenshot = tmp_path / "screen.png"
    Image.new("RGB", (100, 100), "white").save(screenshot)

    artifacts, texts = module.capture_regions(
        {
            "captures_dir": str(tmp_path),
            "region_profile": "test_profile",
            "regions": [{"id": "pot", "kind": "text", "left": 0, "top": 0, "width": 20, "height": 10, "ocr": {"enabled": False}}],
        },
        screenshot,
        "ref",
        enabled=True,
        run_ocr=False,
    )

    assert texts == []
    assert [artifact["kind"] for artifact in artifacts] == ["region_capture", "region_summary"]
    assert artifacts[0]["region_id"] == "pot"
    assert artifacts[1]["region_profile"] == "test_profile"
    assert "pot" in artifacts[1]["regions"]


def test_capture_regions_adds_ocr_result_and_text(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    module = _script_module()
    screenshot = tmp_path / "screen.png"
    Image.new("RGB", (100, 100), "white").save(screenshot)

    def fake_ocr(image_path: Path, config, source_ref: str):
        return module.OcrResult(text="Pot 6.5bb", provider="fake", confidence=88.0, processed_image_path=str(image_path))

    monkeypatch.setattr(module, "extract_text_from_image", fake_ocr)

    artifacts, texts = module.capture_regions(
        {
            "captures_dir": str(tmp_path),
            "regions": [{"id": "pot", "kind": "text", "left": 0, "top": 0, "width": 20, "height": 10, "ocr": {"enabled": True}}],
            "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"scale": 2.0}},
        },
        screenshot,
        "ref",
        enabled=True,
        run_ocr=True,
    )

    assert texts == ["Pot 6.5bb"]
    assert any(artifact["kind"] == "region_ocr_result" and artifact["text"] == "Pot 6.5bb" for artifact in artifacts)
    assert any(artifact["kind"] == "region_ocr_processed_image" for artifact in artifacts)


def test_load_text_prefers_manual_then_region_text(tmp_path):
    module = _script_module()
    manual_args = module.parse_args(["--text", "Hero BTN AhKh", "--ocr"])
    region_args = module.parse_args([])

    manual_text, manual_ocr = module.load_text(manual_args, None, {"ocr": {"enabled": True}}, "ref", ["Pot 6.5bb"])
    region_text, region_ocr = module.load_text(region_args, None, {"ocr": {"enabled": False}}, "ref", ["Pot 6.5bb"])

    assert manual_text == "Hero BTN AhKh"
    assert manual_ocr is None
    assert region_text == "Pot 6.5bb"
    assert region_ocr is None


def test_inbox_preserves_region_artifacts():
    payload = {
        "source": "phase84_region_capture",
        "source_ref": "region_artifacts",
        "mode": "text",
        "text": "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check.",
        "actor": "phase84_actor",
        "auto_parse": True,
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
        "external_artifacts": [
            {"kind": "region_capture", "region_id": "pot", "path": "captures/ref__pot.png"},
            {"kind": "region_ocr_result", "region_id": "pot", "provider": "fake", "confidence": 88, "text": "Pot 6.5bb"},
            {"kind": "region_summary", "region_profile": "test_profile", "regions": {"pot": {"text": "Pot 6.5bb"}}},
        ],
    }

    response = client.post("/decision/inbox", json=payload)

    assert response.status_code == 200
    assert response.json()["external_artifacts"][1]["kind"] == "region_ocr_result"
    history = client.get("/decision/inbox", params={"source": "phase84_region_capture"})
    item = next(item for item in history.json()["items"] if item["source_ref"] == "region_artifacts")
    assert item["external_artifacts"][2]["region_profile"] == "test_profile"
