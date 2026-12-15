from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core.capture_calibration import PROJECT_ROOT, crop_region, resolve_capture_screenshot


CARD_RE = re.compile(r"^[2-9TJQKA][cdhs]$")
DEFAULT_TEMPLATE_DIR = PROJECT_ROOT / "assets" / "card_templates"
DEFAULT_RANK_ROI = {"left": 0.04, "top": 0.04, "width": 0.22, "height": 0.22}
DEFAULT_SUIT_ROI = {"left": 0.04, "top": 0.25, "width": 0.18, "height": 0.18}
TEMPLATE_SIZE = (24, 24)
VALID_RANKS = set("23456789TJQKA")
VALID_SUITS = {"c", "d", "h", "s"}


def recognize_cards_from_crop(crop_path: Path, region: Dict[str, Any], expected_cards: Optional[List[str]] = None) -> Dict[str, Any]:
    hint_source = expected_cards if expected_cards is not None else region.get("card_hint")
    hint_cards = _normalize_cards(hint_source)
    invalid_cards = _invalid_cards(hint_source)
    warnings: List[str] = []
    if invalid_cards:
        warnings.append(f"Invalid card hint values ignored: {', '.join(invalid_cards)}.")

    template_dir = Path(str(region.get("template_dir") or DEFAULT_TEMPLATE_DIR))
    templates = load_card_templates(str(template_dir))
    threshold = float(region.get("template_threshold", 0.72) or 0.72)
    debug: Dict[str, Any] = {
        "expected_count": _expected_card_count(region, hint_cards),
        "image_size": _image_size(crop_path),
        "template_dir": str(template_dir),
        "templates_loaded": {"ranks": sorted(templates["ranks"].keys()), "suits": sorted(templates["suits"].keys())},
        "threshold": threshold,
        "fallback_used": False,
        "segments": [],
        "rank_scores": [],
        "suit_scores": [],
    }

    if not templates["ranks"] or not templates["suits"]:
        if hint_cards:
            warnings.append("Card templates are missing; using card_hint fallback.")
            debug["fallback_used"] = True
            return _result(crop_path, region, hint_cards, 1.0, "template_missing_fallback_hint", warnings, debug)
        warnings.append("Card templates are missing and no card_hint is configured.")
        return _result(crop_path, region, [], 0.0, "template_stub", warnings, debug)

    detected_cards, segment_debug, rank_scores, suit_scores = _detect_cards_with_templates(crop_path, region, templates)
    debug["segments"] = segment_debug
    debug["rank_scores"] = rank_scores
    debug["suit_scores"] = suit_scores
    confidence = round(_average(rank_scores + suit_scores), 4)

    if detected_cards and confidence >= threshold:
        return _result(crop_path, region, detected_cards, confidence, "template_match", warnings, debug)

    warnings.append(f"Template confidence {confidence:g} is below threshold {threshold:g}.")
    if hint_cards:
        debug["fallback_used"] = True
        return _result(crop_path, region, hint_cards, 1.0, "low_confidence_fallback_hint", warnings, debug)
    warnings.append("No card_hint fallback is configured.")
    return _result(crop_path, region, detected_cards if detected_cards and confidence > 0 else [], confidence, "template_stub", warnings, debug)


def recognize_card_regions(
    screenshot_filename: str,
    config: Dict[str, Any],
    regions: Optional[List[Dict[str, Any]]] = None,
    expected_cards_by_region: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, Any]:
    from app.core.capture_calibration import _captures_dir_from_config, _display_path

    screenshot_path = resolve_capture_screenshot(screenshot_filename, _captures_dir_from_config(config))
    captures_dir = _captures_dir_from_config(config)
    source_ref = screenshot_path.stem
    region_items = regions if regions is not None else list(config.get("regions") or [])
    card_regions = [region for region in region_items if _is_card_region(region)]
    results: List[Dict[str, Any]] = []
    artifacts: List[Dict[str, Any]] = []
    expected = expected_cards_by_region or {}

    for region in card_regions:
        region_id = str(region.get("id") or "region")
        crop_path = crop_region(screenshot_path, region, source_ref, captures_dir)
        artifacts.append(
            {
                "kind": "card_region_capture",
                "region_id": region_id,
                "region_kind": str(region.get("kind") or "unknown"),
                "path": _display_path(crop_path),
            }
        )
        result = recognize_cards_from_crop(crop_path, region, expected.get(region_id))
        artifacts.append({"kind": "card_recognition_result", **result})
        results.append(result)

    return {"screenshot": _display_path(screenshot_path), "regions": results, "artifacts": artifacts}


def list_card_templates(template_dir: Optional[str] = None) -> Dict[str, Any]:
    directory = _resolve_template_dir(template_dir)
    ranks = _list_template_family(directory / "ranks")
    suits = _list_template_family(directory / "suits")
    return {"template_dir": _display_path(directory), "ranks": ranks, "suits": suits}


def resolve_card_template(template_type: str, template_key: str, template_dir: Optional[str] = None) -> Path:
    _validate_template_key(template_type, template_key)
    directory = _resolve_template_dir(template_dir)
    family_dir = directory / ("ranks" if template_type == "rank" else "suits")
    path = (family_dir / f"{template_key}.png").resolve()
    if not str(path).startswith(str(directory.resolve())):
        raise ValueError("Template path escapes template directory")
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(template_key)
    return path


def save_card_template(
    screenshot_filename: str,
    config: Dict[str, Any],
    region: Dict[str, Any],
    segment_index: int,
    template_type: str,
    template_key: str,
    roi: Dict[str, float],
    template_dir: Optional[str] = None,
) -> Dict[str, Any]:
    from app.core.capture_calibration import _captures_dir_from_config

    _validate_template_key(template_type, template_key)
    if segment_index < 0:
        raise ValueError("segment_index must be >= 0")
    normalized_roi = _validate_roi(roi)
    directory = _resolve_template_dir(template_dir)
    screenshot_path = resolve_capture_screenshot(screenshot_filename, _captures_dir_from_config(config))
    captures_dir = _captures_dir_from_config(config)
    crop_path = crop_region(screenshot_path, region, screenshot_path.stem, captures_dir)
    segments = segment_card_region(crop_path, region)
    if segment_index >= len(segments):
        raise ValueError(f"segment_index {segment_index} is outside available segment count {len(segments)}")

    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Template capture requires Pillow.") from exc

    family_dir = directory / ("ranks" if template_type == "rank" else "suits")
    family_dir.mkdir(parents=True, exist_ok=True)
    output_path = (family_dir / f"{template_key}.png").resolve()
    if not str(output_path).startswith(str(directory.resolve())):
        raise ValueError("Template output path escapes template directory")

    with Image.open(crop_path) as image:
        gray = image.convert("L")
        segment = segments[segment_index]
        segment_image = gray.crop((segment["left"], segment["top"], segment["left"] + segment["width"], segment["top"] + segment["height"]))
        template_image = _crop_relative(segment_image, normalized_roi)
        template_image.save(output_path)
        width, height = template_image.size
    load_card_templates.cache_clear()
    return {
        "template_type": template_type,
        "template_key": template_key,
        "path": _display_path(output_path),
        "width": width,
        "height": height,
        "segment_index": segment_index,
        "roi": normalized_roi,
        "warnings": [],
    }


@lru_cache(maxsize=8)
def load_card_templates(template_dir: str) -> Dict[str, Dict[str, Any]]:
    directory = Path(template_dir)
    return {
        "ranks": _load_template_family(directory / "ranks"),
        "suits": _load_template_family(directory / "suits"),
    }


def segment_card_region(crop_path: Path, region: Dict[str, Any]) -> List[Dict[str, int]]:
    try:
        from PIL import Image

        with Image.open(crop_path) as image:
            width, height = image.size
    except Exception:
        return []
    count = max(1, _expected_card_count(region, _normalize_cards(region.get("card_hint"))))
    segment_width = max(1, width // count)
    segments = []
    for index in range(count):
        left = index * segment_width
        right = width if index == count - 1 else min(width, left + segment_width)
        segments.append({"index": index, "left": left, "top": 0, "width": max(1, right - left), "height": height})
    return segments


def _detect_cards_with_templates(crop_path: Path, region: Dict[str, Any], templates: Dict[str, Dict[str, Any]]) -> Tuple[List[str], List[Dict[str, int]], List[float], List[float]]:
    from PIL import Image

    cards: List[str] = []
    rank_scores: List[float] = []
    suit_scores: List[float] = []
    segments = segment_card_region(crop_path, region)
    rank_roi = _roi(region.get("rank_roi"), DEFAULT_RANK_ROI)
    suit_roi = _roi(region.get("suit_roi"), DEFAULT_SUIT_ROI)
    with Image.open(crop_path) as image:
        gray = image.convert("L")
        for segment in segments:
            segment_image = gray.crop((segment["left"], segment["top"], segment["left"] + segment["width"], segment["top"] + segment["height"]))
            rank_crop = _crop_relative(segment_image, rank_roi)
            suit_crop = _crop_relative(segment_image, suit_roi)
            rank, rank_score = _best_template_match(rank_crop, templates["ranks"])
            suit, suit_score = _best_template_match(suit_crop, templates["suits"])
            if rank and suit:
                cards.append(f"{rank}{suit}")
            rank_scores.append(rank_score)
            suit_scores.append(suit_score)
    return cards, segments, rank_scores, suit_scores


def _load_template_family(directory: Path) -> Dict[str, Any]:
    if not directory.exists():
        return {}
    loaded: Dict[str, Any] = {}
    try:
        from PIL import Image
    except ImportError:
        return {}
    for path in directory.glob("*.png"):
        key = path.stem
        try:
            loaded[key] = Image.open(path).convert("L").resize(TEMPLATE_SIZE)
        except Exception:
            continue
    return loaded


def _list_template_family(directory: Path) -> List[Dict[str, Any]]:
    if not directory.exists():
        return []
    items = []
    for path in sorted(directory.glob("*.png")):
        try:
            stat = path.stat()
        except OSError:
            continue
        size = _image_size(path)
        items.append(
            {
                "key": path.stem,
                "path": _display_path(path),
                "width": size["width"],
                "height": size["height"],
                "updated_at": stat.st_mtime,
            }
        )
    return items


def _best_template_match(crop: Any, templates: Dict[str, Any]) -> Tuple[str, float]:
    if not templates:
        return "", 0.0
    normalized_crop = crop.convert("L").resize(TEMPLATE_SIZE)
    best_key = ""
    best_score = -1.0
    for key, template in templates.items():
        score = _image_similarity(normalized_crop, template)
        if score > best_score:
            best_key = key
            best_score = score
    return best_key, round(max(0.0, min(1.0, best_score)), 4)


def _image_similarity(left: Any, right: Any) -> float:
    left_pixels = list(left.getdata())
    right_pixels = list(right.getdata())
    if not left_pixels or len(left_pixels) != len(right_pixels):
        return 0.0
    diff = sum(abs(int(a) - int(b)) for a, b in zip(left_pixels, right_pixels))
    return 1.0 - (diff / (255.0 * len(left_pixels)))


def _crop_relative(image: Any, roi: Dict[str, float]) -> Any:
    width, height = image.size
    left = int(width * roi["left"])
    top = int(height * roi["top"])
    right = max(left + 1, int(width * (roi["left"] + roi["width"])))
    bottom = max(top + 1, int(height * (roi["top"] + roi["height"])))
    return image.crop((left, top, min(width, right), min(height, bottom)))


def _roi(value: Any, default: Dict[str, float]) -> Dict[str, float]:
    if not isinstance(value, dict):
        return dict(default)
    roi = dict(default)
    for key in ["left", "top", "width", "height"]:
        try:
            roi[key] = float(value.get(key, roi[key]))
        except (TypeError, ValueError):
            pass
    return roi


def _validate_roi(value: Dict[str, float]) -> Dict[str, float]:
    roi = _roi(value, DEFAULT_RANK_ROI)
    for key in ["left", "top", "width", "height"]:
        if roi[key] < 0 or roi[key] > 1:
            raise ValueError(f"roi.{key} must be between 0 and 1")
    if roi["width"] <= 0 or roi["height"] <= 0:
        raise ValueError("roi width and height must be > 0")
    if roi["left"] + roi["width"] > 1 or roi["top"] + roi["height"] > 1:
        raise ValueError("roi must fit inside the card segment")
    return roi


def _validate_template_key(template_type: str, template_key: str) -> None:
    if template_type not in {"rank", "suit"}:
        raise ValueError("template_type must be rank or suit")
    if template_type == "rank" and template_key not in VALID_RANKS:
        raise ValueError("rank template_key must be one of 2-9,T,J,Q,K,A")
    if template_type == "suit" and template_key not in VALID_SUITS:
        raise ValueError("suit template_key must be one of c,d,h,s")


def _resolve_template_dir(value: Optional[str]) -> Path:
    if not value:
        directory = DEFAULT_TEMPLATE_DIR
    else:
        candidate = Path(value)
        directory = candidate if candidate.is_absolute() else PROJECT_ROOT / candidate
    resolved = directory.resolve()
    allowed = DEFAULT_TEMPLATE_DIR.resolve()
    if resolved != allowed and allowed not in resolved.parents:
        raise ValueError("template_dir must stay inside assets/card_templates")
    return resolved


def _result(crop_path: Path, region: Dict[str, Any], cards: List[str], confidence: float, method: str, warnings: List[str], debug: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "region_id": str(region.get("id") or "region"),
        "region_kind": str(region.get("kind") or "unknown"),
        "cards": cards,
        "confidence": round(confidence, 4),
        "method": method,
        "warnings": warnings,
        "crop_path": _display_path(crop_path),
        "debug": debug,
    }


def _is_card_region(region: Dict[str, Any]) -> bool:
    region_id = str(region.get("id") or "").lower()
    region_kind = str(region.get("kind") or "").lower()
    return region_kind == "cards" or region_id in {"hero_cards", "board"}


def _normalize_cards(value: Any) -> List[str]:
    if value is None:
        return []
    raw_cards = value if isinstance(value, list) else str(value).replace(",", " ").split()
    cards: List[str] = []
    for raw_card in raw_cards:
        card = str(raw_card).strip()
        if not card:
            continue
        normalized = card[0].upper() + card[1:].lower()
        if CARD_RE.match(normalized):
            cards.append(normalized)
    return cards


def _invalid_cards(value: Any) -> List[str]:
    if value is None:
        return []
    raw_cards = value if isinstance(value, list) else str(value).replace(",", " ").split()
    invalid: List[str] = []
    for raw_card in raw_cards:
        card = str(raw_card).strip()
        if not card:
            continue
        normalized = card[0].upper() + card[1:].lower()
        if not CARD_RE.match(normalized):
            invalid.append(card)
    return invalid


def _expected_card_count(region: Dict[str, Any], hint_cards: Optional[List[str]] = None) -> int:
    try:
        configured = int(region.get("expected_card_count") or 0)
    except (TypeError, ValueError):
        configured = 0
    if configured > 0:
        return configured
    if hint_cards:
        return len(hint_cards)
    region_id = str(region.get("id") or "").lower()
    if region_id == "hero_cards":
        return 2
    if region_id == "board":
        return 5
    return 1


def _image_size(path: Path) -> Dict[str, int]:
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
        return {"width": width, "height": height}
    except Exception:
        return {"width": 0, "height": 0}


def _average(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _display_path(path: Path) -> str:
    from app.core.capture_calibration import _display_path as display

    return display(path)
