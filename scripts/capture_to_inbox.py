from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib import error, request


DEFAULT_CONFIG_PATH = Path("config/capture.local.json")
SAFE_REGION_ID_RE = re.compile(r"[^A-Za-z0-9_.-]+")


class OcrResult:
    def __init__(
        self,
        text: str = "",
        provider: str = "none",
        confidence: float = 0.0,
        warnings: Optional[List[str]] = None,
        processed_image_path: Optional[str] = None,
        debug: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.text = text
        self.provider = provider
        self.confidence = confidence
        self.warnings = warnings or []
        self.processed_image_path = processed_image_path
        self.debug = debug or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "provider": self.provider,
            "confidence": self.confidence,
            "warnings": self.warnings,
            "processed_image_path": self.processed_image_path,
            "debug": self.debug,
        }


def ocr_config_for_region(config: Dict[str, Any], region: Dict[str, Any]) -> Dict[str, Any]:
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


def safe_region_id(value: str) -> str:
    safe_value = SAFE_REGION_ID_RE.sub("_", value.strip())
    return safe_value.strip("._") or "region"


def load_config(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def generate_source_ref(config: Dict[str, Any], timestamp: Optional[datetime] = None) -> str:
    timestamp = timestamp or datetime.now()
    table_id = str(config.get("table_id") or "table")
    return f"{table_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}"


def capture_screenshot(config: Dict[str, Any], source_ref: str) -> Path:
    try:
        import mss
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Screenshot capture requires mss and Pillow. Install apps/api/requirements.txt.") from exc

    region = config.get("region") or {}
    monitor = {
        "left": int(region.get("left", 0)),
        "top": int(region.get("top", 0)),
        "width": int(region.get("width", 1280)),
        "height": int(region.get("height", 720)),
    }
    captures_dir = Path(config.get("captures_dir") or "captures")
    captures_dir.mkdir(parents=True, exist_ok=True)
    output_path = captures_dir / f"{source_ref}.png"

    with mss.mss() as screen:
        raw = screen.grab(monitor)
        image = Image.frombytes("RGB", raw.size, raw.rgb)
        image.save(output_path)
    return output_path


def crop_region(image_path: Path, region: Dict[str, Any], source_ref: str, captures_dir: Optional[Path] = None) -> Path:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Region crop requires Pillow.") from exc

    region_id = safe_region_id(str(region.get("id") or "region"))
    output_dir = captures_dir or image_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{source_ref}__{region_id}.png"
    with Image.open(image_path) as image:
        left = int(region.get("left", 0))
        top = int(region.get("top", 0))
        width = int(region.get("width", 1))
        height = int(region.get("height", 1))
        image.crop((left, top, left + width, top + height)).save(output_path)
    return output_path


def capture_regions(
    config: Dict[str, Any],
    screenshot_path: Optional[Path],
    source_ref: str,
    enabled: bool,
    run_ocr: bool = True,
) -> tuple[List[Dict[str, Any]], List[str]]:
    if not enabled or screenshot_path is None:
        return [], []
    artifacts: List[Dict[str, Any]] = []
    region_texts: List[str] = []
    region_results: Dict[str, Dict[str, Any]] = {}
    captures_dir = Path(config.get("captures_dir") or "captures")
    for region in config.get("regions") or []:
        region_id = str(region.get("id") or "region")
        safe_id = safe_region_id(region_id)
        region_kind = str(region.get("kind") or "unknown")
        crop_path = crop_region(screenshot_path, region, source_ref, captures_dir)
        artifacts.append({
            "kind": "region_capture",
            "region_id": region_id,
            "region_kind": region_kind,
            "path": str(crop_path),
        })
        result_payload: Dict[str, Any] = {"path": str(crop_path), "region_kind": region_kind}
        region_config = ocr_config_for_region(config, region)
        if run_ocr and (region_config.get("ocr") or {}).get("enabled", False):
            result = extract_text_from_image(crop_path, region_config, f"{source_ref}__{safe_id}")
            if result.text:
                region_texts.append(result.text)
            if result.processed_image_path:
                artifacts.append({
                    "kind": "region_ocr_processed_image",
                    "region_id": region_id,
                    "path": result.processed_image_path,
                })
            ocr_artifact = {
                "kind": "region_ocr_result",
                "region_id": region_id,
                "region_kind": region_kind,
                **result.to_dict(),
            }
            artifacts.append(ocr_artifact)
            result_payload.update({
                "text": result.text,
                "confidence": result.confidence,
                "provider": result.provider,
                "warnings": result.warnings,
            })
        region_results[region_id] = result_payload
    if artifacts:
        artifacts.append({
            "kind": "region_summary",
            "region_profile": config.get("region_profile", "default"),
            "regions": region_results,
        })
    return artifacts, region_texts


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


def extract_text_from_image(image_path: Path, config: Dict[str, Any], source_ref: str) -> OcrResult:
    ocr_config = config.get("ocr") or {}
    if not ocr_config.get("enabled", False):
        return OcrResult(warnings=["OCR disabled in config."])
    provider = str(ocr_config.get("provider") or "none").lower()
    if provider in {"", "none"}:
        return OcrResult(warnings=["OCR provider is none."])
    if provider != "tesseract":
        return OcrResult(provider=provider, warnings=[f"Unsupported OCR provider: {provider}."])

    processed_path = image_path
    try:
        processed_path = preprocess_image(image_path, config, source_ref)
        import pytesseract
    except Exception as exc:
        return OcrResult(provider="tesseract", warnings=[f"OCR unavailable: {exc}"])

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
        return OcrResult(
            provider="tesseract",
            processed_image_path=str(processed_path),
            warnings=[f"Tesseract failed: {exc}"],
        )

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
    return OcrResult(
        text=" ".join(words),
        provider="tesseract",
        confidence=average_confidence,
        warnings=warnings,
        processed_image_path=str(processed_path),
        debug={"word_count": len(words), "image_path": str(image_path)},
    )


def load_text(
    args: argparse.Namespace,
    screenshot_path: Optional[Path],
    config: Dict[str, Any],
    source_ref: str,
    region_texts: Optional[List[str]] = None,
) -> tuple[str, Optional[OcrResult]]:
    if args.text:
        return args.text, None
    if args.text_file:
        return Path(args.text_file).read_text(encoding="utf-8").strip(), None
    region_text = "\n".join(text for text in (region_texts or []) if text.strip()).strip()
    if region_text:
        return region_text, None
    if screenshot_path is not None and (args.ocr or (config.get("ocr") or {}).get("enabled", False)) and not args.no_ocr:
        result = extract_text_from_image(screenshot_path, config, source_ref)
        return result.text.strip(), result
    return "", None


def build_inbox_payload(
    config: Dict[str, Any],
    source_ref: str,
    text: str,
    screenshot_path: Optional[Path],
    auto_parse: bool,
    ocr_result: Optional[OcrResult] = None,
    extra_artifacts: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    artifacts = []
    if screenshot_path is not None:
        artifacts.append({"kind": "screenshot", "path": str(screenshot_path)})
    if ocr_result is not None:
        if ocr_result.processed_image_path:
            artifacts.append({"kind": "ocr_processed_image", "path": ocr_result.processed_image_path})
        artifacts.append({"kind": "ocr_result", **ocr_result.to_dict()})
    artifacts.extend(extra_artifacts or [])
    return {
        "source": config.get("source", "screen_capture_local"),
        "source_ref": source_ref,
        "mode": "text",
        "text": text,
        "actor": config.get("actor", "local_operator"),
        "auto_parse": auto_parse,
        "defaults": config.get("defaults", {}),
        "external_artifacts": artifacts,
    }


def send_payload(api_base_url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = api_base_url.rstrip("/") + "/decision/inbox"
    data = json.dumps(payload).encode("utf-8")
    http_request = request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(http_request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Inbox request failed with HTTP {exc.code}: {body}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Could not connect to API: {exc.reason}") from exc


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture a screen region and send text/artifacts to PokerBOT inbox.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument("--text", default="")
    parser.add_argument("--text-file", default="")
    parser.add_argument("--source-ref", default="")
    parser.add_argument("--skip-screenshot", action="store_true")
    parser.add_argument("--no-send", action="store_true")
    parser.add_argument("--no-auto-parse", action="store_true")
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--no-ocr", action="store_true")
    parser.add_argument("--allow-empty", action="store_true")
    parser.add_argument("--regions", action="store_true")
    parser.add_argument("--no-regions", action="store_true")
    parser.add_argument("--region-profile", default="")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    config = load_config(Path(args.config))
    if args.region_profile:
        config["region_profile"] = args.region_profile
    source_ref = args.source_ref or generate_source_ref(config)
    screenshot_path = None if args.skip_screenshot else capture_screenshot(config, source_ref)
    use_regions = not args.no_regions and (args.regions or bool(config.get("regions")))
    region_artifacts, region_texts = capture_regions(
        config,
        screenshot_path,
        source_ref,
        use_regions,
        run_ocr=not args.no_ocr,
    )
    text, ocr_result = load_text(args, screenshot_path, config, source_ref, region_texts)
    if not text and not args.allow_empty:
        raise RuntimeError("No text available. Pass --text, --text-file, enable OCR, or use --allow-empty.")
    payload = build_inbox_payload(
        config,
        source_ref,
        text,
        screenshot_path,
        auto_parse=not args.no_auto_parse,
        ocr_result=ocr_result,
        extra_artifacts=region_artifacts,
    )
    if args.no_send:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    response = send_payload(str(config.get("api_base_url", "http://127.0.0.1:8000")), payload)
    print(json.dumps(response, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
