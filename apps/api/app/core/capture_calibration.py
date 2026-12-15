from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CAPTURE_CONFIG_PATH = PROJECT_ROOT / "config" / "capture.local.json"
EXAMPLE_CAPTURE_CONFIG_PATH = PROJECT_ROOT / "config" / "capture.local.example.json"
DEFAULT_CAPTURES_DIR = PROJECT_ROOT / "captures"
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9_. -]+$")
SAFE_REGION_ID_RE = re.compile(r"[^A-Za-z0-9_.-]+")


def load_capture_config(config_path: Optional[Path] = None) -> tuple[Dict[str, Any], Path, bool]:
    path = config_path or DEFAULT_CAPTURE_CONFIG_PATH
    if path.exists():
        return _read_json(path), path, True
    if EXAMPLE_CAPTURE_CONFIG_PATH.exists():
        return _read_json(EXAMPLE_CAPTURE_CONFIG_PATH), path, False
    return _default_capture_config(), path, False


def save_capture_config(config: Dict[str, Any], config_path: Optional[Path] = None) -> Path:
    path = config_path or DEFAULT_CAPTURE_CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def list_capture_screenshots(captures_dir: Optional[Path] = None, limit: int = 20) -> List[Dict[str, Any]]:
    directory = captures_dir or _captures_dir_from_config(load_capture_config()[0])
    if not directory.exists():
        return []
    items = []
    for path in directory.iterdir():
        if not path.is_file() or path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        stat = path.stat()
        items.append(
            {
                "name": path.name,
                "path": _display_path(path),
                "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                "size_bytes": stat.st_size,
            }
        )
    return sorted(items, key=lambda item: item["created_at"], reverse=True)[: max(1, min(limit, 100))]


def resolve_capture_screenshot(filename: str, captures_dir: Optional[Path] = None) -> Path:
    if not filename or "/" in filename or "\\" in filename or not SAFE_FILENAME_RE.match(filename):
        raise ValueError("Invalid screenshot filename")
    directory = (captures_dir or _captures_dir_from_config(load_capture_config()[0])).resolve()
    path = (directory / filename).resolve()
    if directory != path.parent:
        raise ValueError("Screenshot path escapes captures directory")
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def capture_screenshot(config: Dict[str, Any], source_ref: str) -> Path:
    try:
        import mss
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Screen capture requires mss and Pillow.") from exc

    captures_dir = _captures_dir_from_config(config)
    captures_dir.mkdir(parents=True, exist_ok=True)
    region = config.get("region") or {}
    monitor = {
        "left": int(region.get("left", 0)),
        "top": int(region.get("top", 0)),
        "width": max(1, int(region.get("width", 1))),
        "height": max(1, int(region.get("height", 1))),
    }
    output_path = captures_dir / f"{_safe_region_id(source_ref)}.png"
    with mss.mss() as screen:
        raw = screen.grab(monitor)
        image = Image.frombytes("RGB", raw.size, raw.rgb)
        image.save(output_path)
    return output_path


def test_capture_regions(
    screenshot_filename: str,
    config: Dict[str, Any],
    regions: Optional[List[Dict[str, Any]]] = None,
    run_ocr: bool = True,
) -> Dict[str, Any]:
    screenshot_path = resolve_capture_screenshot(screenshot_filename, _captures_dir_from_config(config))
    captures_dir = _captures_dir_from_config(config)
    source_ref = screenshot_path.stem
    region_items = regions if regions is not None else list(config.get("regions") or [])
    results: List[Dict[str, Any]] = []
    artifacts: List[Dict[str, Any]] = []

    for index, region in enumerate(region_items):
        region_id = str(region.get("id") or f"region_{index + 1}")
        region_kind = str(region.get("kind") or "unknown")
        crop_path = crop_region(screenshot_path, region, source_ref, captures_dir)
        crop_artifact = {
            "kind": "region_capture",
            "region_id": region_id,
            "region_kind": region_kind,
            "path": _display_path(crop_path),
        }
        artifacts.append(crop_artifact)
        result = {
            "region_id": region_id,
            "region_kind": region_kind,
            "crop_path": _display_path(crop_path),
            "text": "",
            "provider": "none",
            "confidence": 0.0,
            "warnings": [],
        }
        region_config = _ocr_config_for_region(config, region)
        if run_ocr and (region_config.get("ocr") or {}).get("enabled", False):
            ocr_result = extract_text_from_image(crop_path, region_config, f"{source_ref}__{_safe_region_id(region_id)}")
            result.update(
                {
                    "text": ocr_result["text"],
                    "provider": ocr_result["provider"],
                    "confidence": ocr_result["confidence"],
                    "warnings": ocr_result["warnings"],
                    "processed_image_path": ocr_result.get("processed_image_path"),
                }
            )
            if ocr_result.get("processed_image_path"):
                artifacts.append(
                    {
                        "kind": "region_ocr_processed_image",
                        "region_id": region_id,
                        "path": ocr_result["processed_image_path"],
                    }
                )
            artifacts.append(
                {
                    "kind": "region_ocr_result",
                    "region_id": region_id,
                    "region_kind": region_kind,
                    **ocr_result,
                }
            )
        results.append(result)

    artifacts.append(
        {
            "kind": "region_summary",
            "region_profile": config.get("region_profile", "default"),
            "regions": {item["region_id"]: item for item in results},
        }
    )
    return {"screenshot": _display_path(screenshot_path), "regions": results, "artifacts": artifacts}


def crop_region(image_path: Path, region: Dict[str, Any], source_ref: str, captures_dir: Optional[Path] = None) -> Path:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Region crop requires Pillow.") from exc

    output_dir = captures_dir or image_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    region_id = _safe_region_id(str(region.get("id") or "region"))
    output_path = output_dir / f"{source_ref}__{region_id}.png"
    with Image.open(image_path) as image:
        left = int(region.get("left", 0))
        top = int(region.get("top", 0))
        width = max(1, int(region.get("width", 1)))
        height = max(1, int(region.get("height", 1)))
        image.crop((left, top, left + width, top + height)).save(output_path)
    return output_path


def extract_text_from_image(image_path: Path, config: Dict[str, Any], source_ref: str) -> Dict[str, Any]:
    ocr_config = config.get("ocr") or {}
    if not ocr_config.get("enabled", False):
        return _ocr_result(warnings=["OCR disabled in config."])
    provider = str(ocr_config.get("provider") or "none").lower()
    if provider in {"", "none"}:
        return _ocr_result(warnings=["OCR provider is none."])
    if provider != "tesseract":
        return _ocr_result(provider=provider, warnings=[f"Unsupported OCR provider: {provider}."])

    processed_path = image_path
    try:
        processed_path = preprocess_image(image_path, config, source_ref)
        import pytesseract
    except Exception as exc:
        return _ocr_result(provider="tesseract", warnings=[f"OCR unavailable: {exc}"])

    tesseract_cmd = str(ocr_config.get("tesseract_cmd") or "").strip()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        data = pytesseract.image_to_data(
            str(processed_path),
            lang=str(ocr_config.get("lang") or "eng"),
            output_type=pytesseract.Output.DICT,
        )
    except Exception as exc:
        return _ocr_result(provider="tesseract", processed_image_path=_display_path(processed_path), warnings=[f"Tesseract failed: {exc}"])

    words: List[str] = []
    confidences: List[float] = []
    for word, confidence in zip(data.get("text", []), data.get("conf", [])):
        token = str(word).strip()
        if not token:
            continue
        words.append(token)
        try:
            confidence_value = float(confidence)
        except (TypeError, ValueError):
            continue
        if confidence_value >= 0:
            confidences.append(confidence_value)
    average_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0
    warnings: List[str] = []
    min_confidence = float(ocr_config.get("min_confidence", 45) or 0)
    if average_confidence < min_confidence:
        warnings.append(f"OCR confidence {average_confidence:g} is below threshold {min_confidence:g}.")
    return _ocr_result(
        text=" ".join(words),
        provider="tesseract",
        confidence=average_confidence,
        warnings=warnings,
        processed_image_path=_display_path(processed_path),
        debug={"word_count": len(words), "image_path": _display_path(image_path)},
    )


def preprocess_image(image_path: Path, config: Dict[str, Any], source_ref: str) -> Path:
    ocr_config = config.get("ocr") or {}
    preprocess = ocr_config.get("preprocess") or {}
    if not (ocr_config.get("save_debug", True) or preprocess):
        return image_path
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("OCR preprocessing requires Pillow.") from exc

    image = Image.open(image_path)
    if preprocess.get("grayscale", True):
        image = image.convert("L")
    scale = float(preprocess.get("scale", 1.0) or 1.0)
    if scale != 1.0:
        width, height = image.size
        image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))))
    if preprocess.get("threshold", False):
        image = image.point(lambda pixel: 255 if pixel > 160 else 0)

    output_path = image_path.with_name(f"{source_ref}_ocr.png")
    image.save(output_path)
    return output_path


def _read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _default_capture_config() -> Dict[str, Any]:
    return {
        "api_base_url": "http://127.0.0.1:8000",
        "source": "screen_capture_local",
        "table_id": "table_1",
        "region": {"left": 0, "top": 0, "width": 1280, "height": 720},
        "captures_dir": "captures",
        "region_profile": "default_table",
        "regions": [],
        "ocr": {"enabled": False, "provider": "tesseract", "preprocess": {"grayscale": True, "threshold": False, "scale": 2.0}},
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1, "small_blind": 0.5, "ante": 0},
    }


def _captures_dir_from_config(config: Dict[str, Any]) -> Path:
    value = str(config.get("captures_dir") or "captures")
    path = Path(value)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def _safe_region_id(value: str) -> str:
    safe_value = SAFE_REGION_ID_RE.sub("_", value.strip())
    return safe_value.strip("._") or "region"


def _ocr_config_for_region(config: Dict[str, Any], region: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(config)
    base_ocr = dict(config.get("ocr") or {})
    region_ocr = dict(region.get("ocr") or {})
    preprocess = dict(base_ocr.get("preprocess") or {})
    preprocess.update(region_ocr.get("preprocess") or {})
    base_ocr.update(region_ocr)
    if preprocess:
        base_ocr["preprocess"] = preprocess
    merged["ocr"] = base_ocr
    return merged


def _ocr_result(
    text: str = "",
    provider: str = "none",
    confidence: float = 0.0,
    warnings: Optional[List[str]] = None,
    processed_image_path: Optional[str] = None,
    debug: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "text": text,
        "provider": provider,
        "confidence": confidence,
        "warnings": warnings or [],
        "processed_image_path": processed_image_path,
        "debug": debug or {},
    }
