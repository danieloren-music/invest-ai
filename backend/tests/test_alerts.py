from fastapi.testclient import TestClient

import app.main as main
from app.db import store
from app.models import PushSubscriptionInput
from app.services.alerting import create_alert


def test_alert_center_settings_and_watchlist_routes(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "alerts.json")
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    created = create_alert(
        alert_type="WATCH_OUT",
        ticker="NVDA",
        affected_tickers=["NVDA"],
        title="Unusual volume in NVDA",
        message="Trading volume is elevated.",
        why_it_matters="Review related news and price direction.",
        impact_score=2,
        confidence_score=70,
        severity="MEDIUM",
        source="Market technicals",
        dedupe_key="volume:NVDA",
    )
    assert created is not None
    alert_id = created["id"]
    alerts = client.get("/api/alerts?unread_only=true")
    assert alerts.status_code == 200
    assert len(alerts.json()) == 1
    updated = client.patch(
        f"/api/alerts/{alert_id}",
        json={"action": "snooze", "snooze_minutes": 60},
    )
    assert updated.status_code == 200
    assert updated.json()["snoozed_until"]
    muted_rule = client.patch(
        f"/api/alerts/{alert_id}",
        json={"action": "mute_rule", "snooze_minutes": 60},
    )
    assert muted_rule.status_code == 200
    assert client.patch(
        f"/api/alerts/{alert_id}",
        json={"action": "mute_ticker", "snooze_minutes": 60},
    ).status_code == 200

    settings = client.get("/api/alerts/settings").json()
    assert settings["muted_tickers"] == ["NVDA"]
    assert settings["muted_rules"] == ["volume:NVDA"]
    assert client.post("/api/watchlist", json={"ticker": " msft ", "notes": "Cloud"}).json()[
        "ticker"
    ] == "MSFT"
    assert client.get("/api/watchlist").json() == [
        {"ticker": "MSFT", "notes": "Cloud"}
    ]
    assert client.delete("/api/watchlist/MSFT").status_code == 200


def test_push_subscription_rejects_non_push_and_non_https_urls():
    keys = {"p256dh": "a" * 50, "auth": "b" * 16}
    for endpoint in (
        "http://fcm.googleapis.com/send/secret",
        "https://127.0.0.1/private",
        "https://fcm.googleapis.com:8443/send/secret",
    ):
        try:
            PushSubscriptionInput(endpoint=endpoint, keys=keys)
        except ValueError:
            continue
        raise AssertionError(f"Untrusted push endpoint was accepted: {endpoint}")

    valid = PushSubscriptionInput(
        endpoint="https://fcm.googleapis.com/fcm/send/subscription-id",
        keys=keys,
    )
    assert valid.endpoint.startswith("https://fcm.googleapis.com/")
