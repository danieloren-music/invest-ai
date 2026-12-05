import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from app.config import get_settings
from app.db import store
from app.models import AlertEvent, AlertSettings, AlertSeverity, AlertType

logger = logging.getLogger(__name__)


def alert_settings() -> AlertSettings:
    rows = store.read("alert_settings")
    if not rows:
        return AlertSettings()
    return AlertSettings.model_validate(rows[0].get("settings", rows[0]))


def save_alert_settings(settings: AlertSettings) -> AlertSettings:
    store.upsert(
        "alert_settings",
        {"id": "default", "settings": settings.model_dump(mode="json")},
    )
    return settings


def _send_push(event: AlertEvent, alert_settings_value: AlertSettings) -> int:
    config = get_settings()
    if not (config.push_vapid_public_key and config.push_vapid_private_key):
        return 0
    if not alert_settings_value.push_enabled_by_type.get(event.type, True):
        return 0
    subscriptions = store.read("push_subscriptions")
    sent = 0
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        logger.exception("Web Push is configured but its dependency is unavailable")
        return 0

    for subscription in subscriptions:
        try:
            webpush(
                subscription_info={
                    "endpoint": subscription["endpoint"],
                    "keys": subscription["keys"],
                },
                data=json.dumps(
                    {
                        "id": event.id,
                        "title": event.title,
                        "body": event.message,
                        "ticker": event.ticker,
                        "type": event.type,
                        "url": (
                            f"/?ticker={event.ticker}&alert={event.id}"
                            if event.ticker
                            else f"/?alert={event.id}"
                        ),
                    }
                ),
                vapid_private_key=config.push_vapid_private_key,
                vapid_claims={"sub": config.push_vapid_subject},
                timeout=8,
            )
            sent += 1
        except Exception as exc:
            response = getattr(exc, "response", None)
            status_code = getattr(response, "status_code", None)
            if status_code in (404, 410):
                store.delete("push_subscriptions", subscription["id"])
            elif isinstance(exc, WebPushException):
                logger.warning("Web Push delivery failed with status %s", status_code)
            else:
                logger.exception("Web Push delivery failed")
    return sent


def create_alert(
    *,
    alert_type: AlertType,
    ticker: str | None,
    affected_tickers: list[str],
    title: str,
    message: str,
    why_it_matters: str,
    impact_score: float,
    confidence_score: int,
    severity: AlertSeverity,
    source: str,
    dedupe_key: str,
) -> dict[str, Any] | None:
    settings = alert_settings()
    if (ticker and ticker in settings.muted_tickers) or dedupe_key in settings.muted_rules:
        return None
    now = datetime.now(timezone.utc)
    for existing in store.read("alert_events"):
        if existing.get("dedupe_key") != dedupe_key:
            continue
        created_at = datetime.fromisoformat(existing["created_at"]).replace(
            tzinfo=timezone.utc
        )
        snoozed_until = existing.get("snoozed_until")
        if snoozed_until:
            snooze_time = datetime.fromisoformat(snoozed_until).replace(
                tzinfo=timezone.utc
            )
            if snooze_time > now:
                return None
        if now - created_at < timedelta(hours=4):
            return None
    event = AlertEvent(
        id=str(uuid4()),
        type=alert_type,
        severity=severity,
        ticker=ticker,
        affected_tickers=affected_tickers,
        title=title,
        message=message,
        why_it_matters=why_it_matters,
        impact_score=max(-10.0, min(10.0, impact_score)),
        confidence_score=max(0, min(100, confidence_score)),
        source=source,
        created_at=now,
        dedupe_key=dedupe_key,
    )
    record = event.model_dump(mode="json")
    store.upsert("alert_events", record)
    _send_push(event, settings)
    return record


def subscription_id(endpoint: str) -> str:
    return hashlib.sha256(endpoint.encode("utf-8")).hexdigest()
