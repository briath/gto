import pytest

from pathlib import Path

from test_phase82_capture_artifacts import _script_module


def test_ocr_disabled_returns_warning(tmp_path):
    module = _script_module()
    image = tmp_path / "shot.png"
    image.write_bytes(b"fake")

    result = module.extract_text_from_image(image, {"ocr": {"enabled": False}}, "ref")

    assert result.text == ""
    assert result.provider == "none"
    assert "OCR disabled" in result.warnings[0]


def test_manual_text_overrides_ocr(tmp_path):
    module = _script_module()
    args = module.parse_args(["--text", "Hero BTN AhKh", "--ocr"])
    image = tmp_path / "shot.png"
    image.write_bytes(b"fake")

    text, ocr_result = module.load_text(args, image, {"ocr": {"enabled": True}}, "ref")

    assert text == "Hero BTN AhKh"
    assert ocr_result is None


def test_payload_includes_ocr_artifacts(tmp_path):
    module = _script_module()
    image = tmp_path / "shot.png"
    image.write_bytes(b"fake")
    result = module.OcrResult(
        text="Hero BTN AhKh",
        provider="tesseract",
        confidence=61.4,
        warnings=[],
        processed_image_path=str(tmp_path / "shot_ocr.png"),
        debug={"word_count": 3},
    )

    payload = module.build_inbox_payload(
        {"source": "screen_capture_local", "actor": "local_operator", "defaults": {}},
        "ref",
        result.text,
        image,
        True,
        result,
    )

    assert payload["text"] == "Hero BTN AhKh"
    assert payload["external_artifacts"][0]["kind"] == "screenshot"
    assert payload["external_artifacts"][1]["kind"] == "ocr_processed_image"
    assert payload["external_artifacts"][2]["kind"] == "ocr_result"
    assert payload["external_artifacts"][2]["confidence"] == 61.4


def test_empty_text_requires_allow_empty(tmp_path, monkeypatch):
    module = _script_module()
    config_path = tmp_path / "capture.json"
    config_path.write_text(
        '{"api_base_url":"http://127.0.0.1:8000","source":"test","table_id":"t","ocr":{"enabled":false}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(module, "capture_screenshot", lambda config, source_ref: None)

    with pytest.raises(RuntimeError, match="No text available"):
        module.main(["--config", str(config_path), "--skip-screenshot", "--no-send"])

    assert module.main(["--config", str(config_path), "--skip-screenshot", "--allow-empty", "--no-send"]) == 0


def test_missing_tesseract_returns_warning(tmp_path, monkeypatch):
    module = _script_module()
    image = tmp_path / "shot.png"
    image.write_bytes(b"fake")
    monkeypatch.setattr(module, "preprocess_image", lambda image_path, config, source_ref: image_path)

    result = module.extract_text_from_image(
        image,
        {"ocr": {"enabled": True, "provider": "tesseract", "tesseract_cmd": str(tmp_path / "missing.exe")}},
        "ref",
    )

    assert result.provider == "tesseract"
    assert result.warnings
