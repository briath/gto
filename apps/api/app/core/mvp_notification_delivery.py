from __future__ import annotations

import html
import json
import os
from typing import Optional
from urllib import request as urlrequest

from sqlalchemy.orm import Session

from app.db.repositories import (
    create_or_update_mvp_telegram_message_ref,
    get_mvp_alert_notification,
    get_or_create_mvp_notification_channel_config,
    list_mvp_alert_notifications,
    mark_mvp_alert_notification_failed,
    mark_mvp_alert_notification_sent,
    mark_mvp_alert_notification_skipped,
)
from app.core.telegram_alert_actions import build_telegram_alert_reply_markup
from app.models.schemas import MvpNotificationDeliveryItem, MvpNotificationDeliveryResponse


SUPPORTED_CHANNELS = {"dashboard", "log", "telegram"}
SEVERITY_RANK = {"info": 0, "warning": 1, "critical": 2}


def deliver_mvp_notification(db: Session, notification_id: int) -> MvpNotificationDeliveryItem:
    notification = get_mvp_alert_notification(db, notification_id)
    if notification is None:
        return MvpNotificationDeliveryItem(
            notification_id=notification_id,
            alert_id="missing",
            channel="unknown",
            status_before="missing",
            status_after="missing",
            delivered=False,
            error="notification_not_found",
        )
    return _deliver_notification_row(db, notification)


def deliver_queued_mvp_notifications(
    db: Session,
    *,
    limit: int = 20,
    channel: Optional[str] = None,
) -> MvpNotificationDeliveryResponse:
    safe_limit = max(1, min(int(limit), 200))
    candidates = list_mvp_alert_notifications(db, limit=safe_limit * 4, status="queued", channel=channel)
    per_config_counts: dict[tuple[str, str], int] = {}
    notifications = []
    for notification in candidates:
        config = get_or_create_mvp_notification_channel_config(db, notification.channel, notification.recipient)
        key = (notification.channel, notification.recipient)
        if per_config_counts.get(key, 0) >= (config.max_per_run or safe_limit):
            continue
        notifications.append(notification)
        per_config_counts[key] = per_config_counts.get(key, 0) + 1
        if len(notifications) >= safe_limit:
            break
    items = [_deliver_notification_row(db, notification) for notification in notifications]
    return MvpNotificationDeliveryResponse(
        processed_count=len(items),
        sent_count=sum(1 for item in items if item.status_after == "sent"),
        skipped_count=sum(1 for item in items if item.status_after == "skipped"),
        failed_count=sum(1 for item in items if item.status_after == "failed"),
        items=items,
    )


def _deliver_notification_row(db: Session, notification) -> MvpNotificationDeliveryItem:
    status_before = notification.status
    if notification.status != "queued":
        return MvpNotificationDeliveryItem(
            notification_id=notification.id,
            alert_id=notification.alert_id,
            channel=notification.channel,
            status_before=status_before,
            status_after=notification.status,
            delivered=False,
            error="notification_not_queued",
        )

    try:
        config = get_or_create_mvp_notification_channel_config(db, notification.channel, notification.recipient)
        if not config.enabled:
            updated = mark_mvp_alert_notification_skipped(db, notification)
            return MvpNotificationDeliveryItem(
                notification_id=updated.id,
                alert_id=updated.alert_id,
                channel=updated.channel,
                status_before=status_before,
                status_after=updated.status,
                delivered=False,
                error="channel_disabled",
            )

        if SEVERITY_RANK.get(notification.severity, 0) < SEVERITY_RANK.get(config.min_severity, 0):
            updated = mark_mvp_alert_notification_skipped(db, notification)
            return MvpNotificationDeliveryItem(
                notification_id=updated.id,
                alert_id=updated.alert_id,
                channel=updated.channel,
                status_before=status_before,
                status_after=updated.status,
                delivered=False,
                error=f"severity_below_min:{config.min_severity}",
            )

        if notification.channel not in SUPPORTED_CHANNELS:
            updated = mark_mvp_alert_notification_skipped(db, notification)
            return MvpNotificationDeliveryItem(
                notification_id=updated.id,
                alert_id=updated.alert_id,
                channel=updated.channel,
                status_before=status_before,
                status_after=updated.status,
                delivered=False,
                error=f"unsupported_channel:{updated.channel}",
            )

        if config.dry_run:
            updated = mark_mvp_alert_notification_sent(db, notification)
            return MvpNotificationDeliveryItem(
                notification_id=updated.id,
                alert_id=updated.alert_id,
                channel=updated.channel,
                status_before=status_before,
                status_after=updated.status,
                delivered=True,
                error="dry_run",
            )

        if notification.channel == "log":
            print(f"[mvp-alert-notification] {notification.severity} {notification.alert_id}: {notification.message}")
        elif notification.channel == "telegram":
            _deliver_telegram_notification(db, notification)

        updated = mark_mvp_alert_notification_sent(db, notification)
        return MvpNotificationDeliveryItem(
            notification_id=updated.id,
            alert_id=updated.alert_id,
            channel=updated.channel,
            status_before=status_before,
            status_after=updated.status,
            delivered=True,
        )
    except Exception as exc:
        updated = mark_mvp_alert_notification_failed(db, notification, str(exc))
        return MvpNotificationDeliveryItem(
            notification_id=updated.id,
            alert_id=updated.alert_id,
            channel=updated.channel,
            status_before=status_before,
            status_after=updated.status,
            delivered=False,
            error=str(exc),
        )


def format_telegram_notification_message(notification) -> str:
    metadata = {}
    try:
        metadata = json.loads(notification.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {}
    owner = metadata.get("assigned_to") or "unassigned"
    lines = [
        f"[MVP Alert] {html.escape(str(notification.severity))}",
        f"Type: {html.escape(str(notification.notification_type))}",
        f"Alert: {html.escape(str(notification.alert_id))}",
        f"Message: {html.escape(str(notification.message))}",
        f"Owner: {html.escape(str(owner))}",
        f"Status: {html.escape(str(notification.status))}",
    ]
    for key in ("run_id", "worker_id", "batch_id"):
        if key in metadata and metadata.get(key) is not None:
            lines.append(f"{key}: {html.escape(str(metadata.get(key)))}")
    return "\n".join(lines)


def _deliver_telegram_notification(db: Session, notification) -> None:
    if os.getenv("TELEGRAM_ENABLED", "false").lower() not in {"1", "true", "yes", "on"}:
        raise RuntimeError("telegram_disabled")
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("telegram_missing_token_or_chat_id")
    timeout = int(os.getenv("TELEGRAM_TIMEOUT_SECONDS", "10"))
    payload = {
        "chat_id": chat_id,
        "text": format_telegram_notification_message(notification),
        "parse_mode": os.getenv("TELEGRAM_PARSE_MODE", "HTML"),
        "reply_markup": build_telegram_alert_reply_markup(notification.alert_id),
    }
    response = _post_telegram_message(f"https://api.telegram.org/bot{token}/sendMessage", payload, timeout)
    _save_telegram_message_ref_from_response(db, notification, response)


def _post_telegram_message(url: str, payload: dict, timeout: int) -> dict:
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


def _save_telegram_message_ref_from_response(db: Session, notification, response: Optional[dict]) -> None:
    if not isinstance(response, dict):
        return
    result = response.get("result") if response.get("ok", True) else None
    if not isinstance(result, dict):
        return
    chat = result.get("chat") or {}
    chat_id = chat.get("id")
    message_id = result.get("message_id")
    if chat_id is None or message_id is None:
        return
    create_or_update_mvp_telegram_message_ref(
        db,
        alert_id=notification.alert_id,
        notification_id=notification.id,
        chat_id=str(chat_id),
        message_id=str(message_id),
        channel=notification.channel,
        recipient=notification.recipient,
        status="sent",
        metadata={"source": "sendMessage"},
    )
