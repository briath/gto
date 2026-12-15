from __future__ import annotations

import json
import os
import html
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional, Set
from urllib import request as urlrequest

from sqlalchemy.orm import Session

from app.db.repositories import (
    acknowledge_mvp_worker_alert,
    assign_mvp_worker_alert,
    create_or_update_mvp_telegram_message_ref,
    get_mvp_worker_alert_state,
    list_mvp_alert_notifications,
    mark_mvp_telegram_message_ref_updated,
    mark_mvp_telegram_message_ref_update_failed,
    resolve_mvp_worker_alert,
    snooze_mvp_worker_alert,
)


CALLBACK_PREFIX = "mvp_alert"
SUPPORTED_CALLBACK_ACTIONS = {"ack", "assign", "snooze", "resolve"}


@dataclass(frozen=True)
class TelegramAlertCallback:
    action: str
    alert_id: str
    minutes: Optional[int] = None


@dataclass(frozen=True)
class TelegramAlertActionResult:
    ok: bool
    action: str
    alert_id: str
    actor: str
    message: str
    status: str = "unknown"
    role: str = "unknown"


@dataclass(frozen=True)
class TelegramActionAuthorization:
    allowed: bool
    reason: str
    role: str


@dataclass(frozen=True)
class TelegramMessageUpdateResult:
    updated: bool
    error: Optional[str] = None


def build_telegram_alert_callback(action: str, alert_id: str, *, minutes: Optional[int] = None) -> str:
    if action not in SUPPORTED_CALLBACK_ACTIONS:
        raise ValueError(f"unsupported_telegram_action:{action}")
    if action == "snooze":
        safe_minutes = max(1, min(int(minutes or 30), 1440))
        return f"{CALLBACK_PREFIX}:snooze:{alert_id}:{safe_minutes}"
    return f"{CALLBACK_PREFIX}:{action}:{alert_id}"


def parse_telegram_alert_callback(data: str) -> TelegramAlertCallback:
    parts = str(data or "").split(":")
    if len(parts) < 3 or parts[0] != CALLBACK_PREFIX:
        raise ValueError("invalid_callback_prefix")
    action = parts[1]
    if action not in SUPPORTED_CALLBACK_ACTIONS:
        raise ValueError(f"unsupported_telegram_action:{action}")
    alert_id = parts[2].strip()
    if not alert_id:
        raise ValueError("missing_alert_id")
    if action == "snooze":
        minutes = int(parts[3]) if len(parts) > 3 and parts[3] else 30
        return TelegramAlertCallback(action=action, alert_id=alert_id, minutes=max(1, min(minutes, 1440)))
    return TelegramAlertCallback(action=action, alert_id=alert_id)


def parse_telegram_user_ids(value: Optional[str]) -> Set[str]:
    user_ids = set()
    for item in str(value or "").split(","):
        user_id = item.strip()
        if user_id:
            user_ids.add(user_id)
    return user_ids


def authorize_telegram_alert_action(user_id: Optional[Any], action: str) -> TelegramActionAuthorization:
    safe_user_id = str(user_id or "").strip()
    if os.getenv("TELEGRAM_ALLOW_ALL_ACTIONS", "false").lower() in {"1", "true", "yes", "on"}:
        return TelegramActionAuthorization(allowed=True, reason="allow_all", role="allow_all")

    admin_ids = parse_telegram_user_ids(os.getenv("TELEGRAM_ADMIN_USER_IDS"))
    allowed_ids = parse_telegram_user_ids(os.getenv("TELEGRAM_ALLOWED_USER_IDS"))
    if not safe_user_id:
        return TelegramActionAuthorization(allowed=False, reason="missing_user_id", role="unknown")
    if safe_user_id in admin_ids:
        return TelegramActionAuthorization(allowed=True, reason="admin_allowed", role="admin")
    if safe_user_id in allowed_ids:
        if action == "resolve":
            return TelegramActionAuthorization(allowed=False, reason="resolve_requires_admin", role="allowed")
        return TelegramActionAuthorization(allowed=True, reason="operator_allowed", role="allowed")
    if not admin_ids and not allowed_ids:
        return TelegramActionAuthorization(allowed=False, reason="policy_not_configured", role="unknown")
    return TelegramActionAuthorization(allowed=False, reason="user_not_allowed", role="unknown")


def build_telegram_alert_reply_markup(alert_id: str) -> Dict[str, Any]:
    buttons = [
        [
            {"text": "Принять", "callback_data": build_telegram_alert_callback("ack", alert_id)},
            {"text": "Назначить на меня", "callback_data": build_telegram_alert_callback("assign", alert_id)},
        ],
        [
            {"text": "Отложить 30 мин", "callback_data": build_telegram_alert_callback("snooze", alert_id, minutes=30)},
            {"text": "Закрыть", "callback_data": build_telegram_alert_callback("resolve", alert_id)},
        ],
    ]
    dashboard_url = os.getenv("MVP_DASHBOARD_URL")
    if dashboard_url:
        buttons.append([{"text": "Dashboard", "url": dashboard_url}])
    return {"inline_keyboard": buttons}


def build_telegram_action_state_reply_markup() -> Optional[Dict[str, Any]]:
    dashboard_url = os.getenv("MVP_DASHBOARD_URL")
    if not dashboard_url:
        return None
    return {"inline_keyboard": [[{"text": "Dashboard", "url": dashboard_url}]]}


def format_telegram_alert_action_state_message(result: TelegramAlertActionResult, *, now: Optional[datetime] = None) -> str:
    timestamp = (now or datetime.utcnow()).isoformat(timespec="seconds") + "Z"
    lines = [
        "[MVP Alert Updated]",
        f"Alert: {html.escape(str(result.alert_id))}",
        f"Action: {html.escape(str(result.action))}",
        f"Status: {html.escape(str(result.status))}",
        f"Actor: {html.escape(str(result.actor))}",
        f"Role: {html.escape(str(result.role))}",
        f"Time: {html.escape(timestamp)}",
        f"Result: {html.escape(str(result.message))}",
    ]
    return "\n".join(lines)


def process_telegram_alert_callback(db: Session, update: Dict[str, Any]) -> TelegramAlertActionResult:
    callback_query = update.get("callback_query") or {}
    data = callback_query.get("data") or ""
    callback = parse_telegram_alert_callback(data)
    telegram_user = callback_query.get("from") or {}
    actor = _telegram_actor(telegram_user)
    auth = authorize_telegram_alert_action(telegram_user.get("id"), callback.action)
    if not auth.allowed:
        return TelegramAlertActionResult(
            ok=False,
            action=callback.action,
            alert_id=callback.alert_id,
            actor=actor,
            message=f"Action forbidden: {auth.reason}.",
            status="forbidden",
            role=auth.role,
        )

    if not _known_alert(db, callback.alert_id):
        return TelegramAlertActionResult(
            ok=False,
            action=callback.action,
            alert_id=callback.alert_id,
            actor=actor,
            message="Alert not found.",
            status="missing",
            role=auth.role,
        )

    save_telegram_message_ref_from_callback(db, callback_query, callback.alert_id)
    note = _telegram_note(telegram_user)
    if callback.action == "ack":
        state = acknowledge_mvp_worker_alert(db, callback.alert_id, actor=actor, note=note)
        message = "Alert acknowledged."
    elif callback.action == "assign":
        state = assign_mvp_worker_alert(db, callback.alert_id, actor=actor, assigned_to=actor, note=note)
        message = "Alert assigned to you."
    elif callback.action == "snooze":
        minutes = callback.minutes or 30
        state = snooze_mvp_worker_alert(db, callback.alert_id, actor=actor, minutes=minutes, note=note)
        message = f"Alert snoozed for {minutes} minutes."
    elif callback.action == "resolve":
        state = resolve_mvp_worker_alert(db, callback.alert_id, actor=actor, note=note)
        message = "Alert resolved."
    else:
        raise ValueError(f"unsupported_telegram_action:{callback.action}")

    return TelegramAlertActionResult(
        ok=True,
        action=callback.action,
        alert_id=callback.alert_id,
        actor=actor,
        message=message,
        status=state.status,
        role=auth.role,
    )


def answer_telegram_callback_query(callback_query_id: str, text: str) -> None:
    if not callback_query_id:
        return
    if os.getenv("TELEGRAM_ENABLED", "false").lower() not in {"1", "true", "yes", "on"}:
        return
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        return
    timeout = int(os.getenv("TELEGRAM_TIMEOUT_SECONDS", "10"))
    payload = {"callback_query_id": callback_query_id, "text": text, "show_alert": False}
    _post_telegram_api(f"https://api.telegram.org/bot{token}/answerCallbackQuery", payload, timeout)


def edit_telegram_callback_message(callback_query: Dict[str, Any], result: TelegramAlertActionResult) -> TelegramMessageUpdateResult:
    if not result.ok:
        return TelegramMessageUpdateResult(updated=False, error="action_not_successful")
    message = callback_query.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    message_id = message.get("message_id")
    if not chat_id or not message_id:
        return TelegramMessageUpdateResult(updated=False, error="missing_message_reference")
    if os.getenv("TELEGRAM_ENABLED", "false").lower() not in {"1", "true", "yes", "on"}:
        return TelegramMessageUpdateResult(updated=False, error="telegram_disabled")
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        return TelegramMessageUpdateResult(updated=False, error="telegram_missing_token")
    timeout = int(os.getenv("TELEGRAM_TIMEOUT_SECONDS", "10"))
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": format_telegram_alert_action_state_message(result),
        "parse_mode": os.getenv("TELEGRAM_PARSE_MODE", "HTML"),
    }
    reply_markup = build_telegram_action_state_reply_markup()
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        _post_telegram_api(f"https://api.telegram.org/bot{token}/editMessageText", payload, timeout)
    except Exception as exc:
        return TelegramMessageUpdateResult(updated=False, error=str(exc))
    return TelegramMessageUpdateResult(updated=True)


def save_telegram_message_ref_from_callback(db: Session, callback_query: Dict[str, Any], alert_id: str):
    message = callback_query.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    message_id = message.get("message_id")
    if chat_id is None or message_id is None:
        return None
    return create_or_update_mvp_telegram_message_ref(
        db,
        alert_id=alert_id,
        notification_id=None,
        chat_id=str(chat_id),
        message_id=str(message_id),
        channel="telegram",
        recipient="telegram",
        status="callback_seen",
        metadata={"source": "callback"},
    )


def update_telegram_message_ref(db: Session, ref, result: TelegramAlertActionResult) -> TelegramMessageUpdateResult:
    if not result.ok:
        return TelegramMessageUpdateResult(updated=False, error="action_not_successful")
    if os.getenv("TELEGRAM_ENABLED", "false").lower() not in {"1", "true", "yes", "on"}:
        mark_mvp_telegram_message_ref_update_failed(db, ref, "telegram_disabled")
        return TelegramMessageUpdateResult(updated=False, error="telegram_disabled")
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        mark_mvp_telegram_message_ref_update_failed(db, ref, "telegram_missing_token")
        return TelegramMessageUpdateResult(updated=False, error="telegram_missing_token")
    timeout = int(os.getenv("TELEGRAM_TIMEOUT_SECONDS", "10"))
    payload = {
        "chat_id": ref.chat_id,
        "message_id": ref.message_id,
        "text": format_telegram_alert_action_state_message(result),
        "parse_mode": os.getenv("TELEGRAM_PARSE_MODE", "HTML"),
    }
    reply_markup = build_telegram_action_state_reply_markup()
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        _post_telegram_api(f"https://api.telegram.org/bot{token}/editMessageText", payload, timeout)
    except Exception as exc:
        mark_mvp_telegram_message_ref_update_failed(db, ref, str(exc))
        return TelegramMessageUpdateResult(updated=False, error=str(exc))
    mark_mvp_telegram_message_ref_updated(db, ref)
    return TelegramMessageUpdateResult(updated=True)


def _known_alert(db: Session, alert_id: str) -> bool:
    if get_mvp_worker_alert_state(db, alert_id) is not None:
        return True
    notifications = list_mvp_alert_notifications(db, limit=500)
    return any(item.alert_id == alert_id for item in notifications)


def _telegram_actor(user: Dict[str, Any]) -> str:
    user_id = user.get("id")
    if user_id:
        return f"telegram:{user_id}"
    return "telegram:unknown"


def _telegram_note(user: Dict[str, Any]) -> str:
    username = user.get("username")
    if username:
        return f"Telegram inline action by @{username}"
    return "Telegram inline action"


def _post_telegram_api(url: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urlrequest.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urlrequest.urlopen(req, timeout=timeout) as response:
        if response.status >= 400:
            raise RuntimeError(f"telegram_http_{response.status}")
        raw = response.read().decode("utf-8")
    try:
        parsed = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
