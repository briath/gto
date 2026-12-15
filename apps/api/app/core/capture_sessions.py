from __future__ import annotations

import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from app.core.capture_calibration import capture_screenshot, test_capture_regions
from app.core.card_recognition import recognize_card_regions
from app.core.situation_parser import parse_situation_text


ScreenshotProvider = Callable[[Dict[str, Any], str], Path]
InboxSender = Callable[[str, str, List[Dict[str, Any]], Dict[str, Any], str], int]
DecisionAdvisor = Callable[[Any, Dict[str, Any]], Dict[str, Any]]
TickRecorder = Callable[[Dict[str, Any], Dict[str, Any]], None]


def run_capture_session_tick(
    config: Dict[str, Any],
    *,
    session_id: str,
    auto_ocr: bool = True,
    auto_recognize_cards: bool = True,
    auto_send_inbox: bool = False,
    screenshot_provider: Optional[ScreenshotProvider] = None,
    inbox_sender: Optional[InboxSender] = None,
    decision_advisor: Optional[DecisionAdvisor] = None,
) -> Dict[str, Any]:
    source_ref = f"{session_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')}"
    screenshot_path = (screenshot_provider or capture_screenshot)(config, source_ref)
    screenshot_filename = screenshot_path.name
    artifacts: List[Dict[str, Any]] = [
        {"kind": "capture_session_screenshot", "path": _display_path(screenshot_path), "source_ref": source_ref}
    ]
    warnings: List[str] = []
    ocr_regions: List[Dict[str, Any]] = []
    card_regions: List[Dict[str, Any]] = []

    if auto_ocr:
        ocr_result = test_capture_regions(screenshot_filename, config, list(config.get("regions") or []), run_ocr=True)
        ocr_regions = list(ocr_result.get("regions") or [])
        artifacts.extend(list(ocr_result.get("artifacts") or []))
        for region in ocr_regions:
            warnings.extend(str(item) for item in region.get("warnings") or [])

    if auto_recognize_cards:
        card_result = recognize_card_regions(screenshot_filename, config, list(config.get("regions") or []))
        card_regions = list(card_result.get("regions") or [])
        artifacts.extend(list(card_result.get("artifacts") or []))
        for region in card_regions:
            warnings.extend(str(item) for item in region.get("warnings") or [])

    text = build_capture_session_text(config, ocr_regions, card_regions)
    parse_result = _parse_capture_text(text, config)
    missing_fields = list(parse_result.get("missing_fields") or [])
    situation = parse_result.get("situation")
    advisor_response: Optional[Dict[str, Any]] = None
    decision_status = "parsed" if parse_result.get("valid") else "needs_review"
    warnings.extend(str(item) for item in parse_result.get("warnings") or [])
    warnings.extend(str(item) for item in parse_result.get("errors") or [])

    if parse_result.get("valid") and situation is not None and decision_advisor is not None:
        advisor_response = decision_advisor(situation, config)
        if advisor_response:
            decision_status = "recommended" if advisor_response.get("best_action") or advisor_response.get("actions") else "needs_review"
            warnings.extend(str(item) for item in advisor_response.get("warnings") or [])

    inbox_id: Optional[int] = None
    if auto_send_inbox and inbox_sender is not None:
        inbox_id = inbox_sender(text, source_ref, artifacts, config, str(config.get("source") or "screen_capture_local"))

    return {
        "session_id": session_id,
        "source_ref": source_ref,
        "screenshot": _display_path(screenshot_path),
        "captured_at": datetime.utcnow().isoformat(),
        "text": text,
        "ocr_regions": ocr_regions,
        "card_regions": card_regions,
        "parse_result": parse_result,
        "situation": situation,
        "advisor_response": advisor_response,
        "decision_status": decision_status,
        "missing_fields": missing_fields,
        "warnings": list(dict.fromkeys(warnings)),
        "artifacts": artifacts,
        "inbox_id": inbox_id,
    }


def build_capture_session_text(
    config: Dict[str, Any],
    ocr_regions: List[Dict[str, Any]],
    card_regions: List[Dict[str, Any]],
) -> str:
    lines: List[str] = []
    defaults = config.get("defaults") or {}
    if defaults.get("hero_position"):
        lines.append(f"Hero position {defaults['hero_position']}.")
    if defaults.get("villain_position"):
        lines.append(f"Villain position {defaults['villain_position']}.")
    if defaults.get("big_blind") is not None:
        lines.append(f"Big blind {defaults['big_blind']}.")

    for region in card_regions:
        cards = " ".join(region.get("cards") or [])
        if not cards:
            continue
        region_id = str(region.get("region_id") or "")
        if region_id == "hero_cards":
            lines.append(f"Hero cards {cards}.")
        elif region_id == "board":
            lines.append(f"Board {cards}.")
        else:
            lines.append(f"{region_id} cards {cards}.")

    for region in ocr_regions:
        text = str(region.get("text") or "").strip()
        if not text:
            continue
        region_id = str(region.get("region_id") or "region")
        lines.append(f"{region_id}: {text}")

    return "\n".join(lines).strip()


def _parse_capture_text(text: str, config: Dict[str, Any]) -> Dict[str, Any]:
    if not text.strip():
        return {
            "valid": False,
            "situation": None,
            "confidence": 0.0,
            "confidence_level": "invalid",
            "warnings": ["Capture tick produced empty text."],
            "missing_fields": ["hero_cards", "board_cards", "hero_stack", "villain_stack", "pot_size"],
            "errors": [],
            "parsed_fields": {},
        }
    return parse_situation_text(text, dict(config.get("defaults") or {}))


class CaptureSessionManager:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def start(
        self,
        config: Dict[str, Any],
        *,
        interval_ms: int,
        auto_ocr: bool,
        auto_recognize_cards: bool,
        auto_send_inbox: bool,
        inbox_sender: Optional[InboxSender] = None,
        decision_advisor: Optional[DecisionAdvisor] = None,
        tick_recorder: Optional[TickRecorder] = None,
    ) -> Dict[str, Any]:
        session_id = f"cap_{uuid.uuid4().hex[:12]}"
        stop_event = threading.Event()
        session = {
            "session_id": session_id,
            "status": "running",
            "started_at": datetime.utcnow().isoformat(),
            "stopped_at": None,
            "last_tick_at": None,
            "tick_count": 0,
            "interval_ms": max(1000, int(interval_ms or 3000)),
            "auto_ocr": auto_ocr,
            "auto_recognize_cards": auto_recognize_cards,
            "auto_send_inbox": auto_send_inbox,
            "source": str(config.get("source") or "screen_capture_local"),
            "config": config,
            "last_tick": None,
            "last_error": None,
            "_stop_event": stop_event,
            "_inbox_sender": inbox_sender,
            "_decision_advisor": decision_advisor,
            "_tick_recorder": tick_recorder,
        }
        thread = threading.Thread(target=self._loop, args=(session_id,), daemon=True)
        session["_thread"] = thread
        with self._lock:
            self._sessions[session_id] = session
        thread.start()
        return self.read(session_id)

    def stop(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            session = self._get(session_id)
            session["_stop_event"].set()
        thread = session.get("_thread")
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)
        with self._lock:
            if session.get("status") == "running":
                session["status"] = "stopped"
            session["stopped_at"] = datetime.utcnow().isoformat()
            return self._public(session)

    def list(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._public(session) for session in sorted(self._sessions.values(), key=lambda item: item["started_at"], reverse=True)]

    def read(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            return self._public(self._get(session_id))

    def last_tick(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._get(session_id).get("last_tick")

    def tick(self, session_id: str, screenshot_provider: Optional[ScreenshotProvider] = None) -> Dict[str, Any]:
        with self._lock:
            session = self._get(session_id)
            session["status"] = "running" if session.get("status") != "stopped" else session["status"]
        result = run_capture_session_tick(
            session["config"],
            session_id=session_id,
            auto_ocr=session["auto_ocr"],
            auto_recognize_cards=session["auto_recognize_cards"],
            auto_send_inbox=session["auto_send_inbox"],
            screenshot_provider=screenshot_provider,
            inbox_sender=session.get("_inbox_sender"),
            decision_advisor=session.get("_decision_advisor"),
        )
        recorder = session.get("_tick_recorder")
        if recorder is not None:
            recorder(result, session["config"])
        with self._lock:
            session["last_tick"] = result
            session["last_tick_at"] = result["captured_at"]
            session["tick_count"] += 1
            session["last_error"] = None
            return result

    def stop_all(self) -> None:
        for session in self.list():
            self.stop(session["session_id"])

    def _loop(self, session_id: str) -> None:
        while True:
            with self._lock:
                session = self._sessions.get(session_id)
                if session is None:
                    return
                interval = session["interval_ms"] / 1000
                stop_event = session["_stop_event"]
            if stop_event.wait(interval):
                return
            try:
                result = run_capture_session_tick(
                    session["config"],
                    session_id=session_id,
                    auto_ocr=session["auto_ocr"],
                    auto_recognize_cards=session["auto_recognize_cards"],
                    auto_send_inbox=session["auto_send_inbox"],
                    inbox_sender=session.get("_inbox_sender"),
                    decision_advisor=session.get("_decision_advisor"),
                )
                recorder = session.get("_tick_recorder")
                if recorder is not None:
                    recorder(result, session["config"])
                with self._lock:
                    session["last_tick"] = result
                    session["last_tick_at"] = result["captured_at"]
                    session["tick_count"] += 1
                    session["last_error"] = None
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                with self._lock:
                    session["status"] = "error"
                    session["last_error"] = str(exc)

    def _get(self, session_id: str) -> Dict[str, Any]:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(session_id)
        return session

    def _public(self, session: Dict[str, Any]) -> Dict[str, Any]:
        return {key: value for key, value in session.items() if not key.startswith("_")}


def _display_path(path: Path) -> str:
    try:
        from app.core.capture_calibration import PROJECT_ROOT

        return str(path.resolve().relative_to(PROJECT_ROOT))
    except Exception:
        return str(path)


capture_session_manager = CaptureSessionManager()
