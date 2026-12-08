from datetime import datetime, timezone

from fastapi.testclient import TestClient

import app.main as main
import app.scheduler as scheduler
from app.config import Settings
from app.db import store
from app.models import AlertSettings, Candle, HoldingInput, Quote


def test_health_is_restricted_to_loopback_clients():
    client = TestClient(main.app, client=("203.0.113.10", 1234))
    assert client.get("/health").status_code == 403


def test_health_rejects_unconfigured_origins():
    client = TestClient(main.app, client=("127.0.0.1", 1234))
    response = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert response.status_code == 403


def test_health_allows_local_frontend_origin():
    client = TestClient(main.app, client=("127.0.0.1", 1234))
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200


def test_security_headers_are_present_on_allowed_and_rejected_responses():
    local_client = TestClient(main.app, client=("127.0.0.1", 1234))
    remote_client = TestClient(main.app, client=("203.0.113.10", 1234))
    responses = [local_client.get("/health"), remote_client.get("/health")]

    for response in responses:
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert response.headers["Permissions-Policy"] == (
            "camera=(), microphone=(), geolocation=()"
        )


def test_vercel_requires_deployment_protection_and_skips_scheduler(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "production")
    settings = Settings(vercel_deployment_protected=False)
    scheduler_calls = []
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr(store, "read", lambda table: [{"ticker": "TEST"}])
    monkeypatch.setattr(main, "start_scheduler", lambda: scheduler_calls.append("start"))
    monkeypatch.setattr(main, "stop_scheduler", lambda: scheduler_calls.append("stop"))

    with TestClient(main.app, client=("127.0.0.1", 1234)) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert scheduler_calls == []


def test_cron_scan_requires_configured_bearer_secret(monkeypatch):
    settings = Settings(cron_secret="")
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    client = TestClient(main.app, client=("127.0.0.1", 1234))
    assert client.get("/api/cron/scan").status_code == 503

    settings = Settings(cron_secret="unit-test-cron-secret")
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    monkeypatch.setattr(main, "run_scan", lambda: {"alerts_created": 1})

    assert client.get("/api/cron/scan").status_code == 401
    response = client.get(
        "/api/cron/scan",
        headers={"Authorization": "Bearer unit-test-cron-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"alerts_created": 1}


def test_holding_input_rejects_non_finite_amounts_and_invalid_tickers():
    try:
        HoldingInput(ticker="NVDA", quantity=float("inf"), cost_basis=100)
    except ValueError:
        pass
    else:
        raise AssertionError("Infinite quantities must be rejected.")

    try:
        HoldingInput(ticker="NVDA;DROP", quantity=1, cost_basis=100)
    except ValueError:
        pass
    else:
        raise AssertionError("Unsupported ticker characters must be rejected.")


def test_scan_endpoint_runs_the_pipeline_without_external_services(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    store.upsert(
        "portfolio_holdings",
        {"ticker": "SMOKE", "quantity": 1.0, "cost_basis": 90.0, "notes": None},
    )
    monkeypatch.setattr(scheduler, "scan_news", lambda tickers: [])
    monkeypatch.setattr(scheduler, "analyze_stored_news", lambda tickers, **_: [])
    monkeypatch.setattr(
        scheduler,
        "history",
        lambda ticker, timeframe: [
            Candle(
                time=1,
                open=99,
                high=101,
                low=98,
                close=100,
                volume=1_000_000,
            )
        ],
    )
    monkeypatch.setattr(
        scheduler,
        "quote",
        lambda ticker: Quote(
            ticker=ticker,
            company_name=ticker,
            price=100,
            previous_close=99,
            daily_change_pct=1,
            updated_at=datetime.now(timezone.utc),
        ),
    )
    monkeypatch.setattr(
        scheduler,
        "technicals",
        lambda ticker: {
            "daily_return": 1.0,
            "sma20": 99.0,
            "sma50": 98.0,
            "rsi14": 55.0,
            "volume_ratio": 1.0,
            "volatility": 2.0,
        },
    )
    monkeypatch.setattr(main, "run_scan", scheduler.run_scan)

    client = TestClient(main.app, client=("127.0.0.1", 1234))
    response = client.post("/api/scan/run")

    assert response.status_code == 200
    result = response.json()
    assert result["scanned_tickers"] == ["SMOKE", "^GSPC", "^IXIC", "SOXX"]
    assert result["recommendations"][0]["ticker"] == "SMOKE"


def test_muted_ticker_still_receives_recommendation_updates(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    store.upsert(
        "portfolio_holdings",
        {"ticker": "SMOKE", "quantity": 1.0, "cost_basis": 90.0, "notes": None},
    )
    store.upsert(
        "alert_settings",
        {
            "id": "default",
            "settings": AlertSettings(muted_tickers=["SMOKE"]).model_dump(mode="json"),
        },
    )
    monkeypatch.setattr(scheduler, "scan_news", lambda tickers: [])
    monkeypatch.setattr(scheduler, "analyze_stored_news", lambda tickers, **_: [])
    monkeypatch.setattr(
        scheduler,
        "history",
        lambda ticker, timeframe: [
            Candle(
                time=1,
                open=99,
                high=101,
                low=98,
                close=100,
                volume=1_000_000,
            )
        ],
    )
    monkeypatch.setattr(
        scheduler,
        "quote",
        lambda ticker: Quote(
            ticker=ticker,
            company_name=ticker,
            price=100,
            previous_close=99,
            daily_change_pct=1,
            updated_at=datetime.now(timezone.utc),
        ),
    )
    monkeypatch.setattr(
        scheduler,
        "technicals",
        lambda ticker: {
            "daily_return": 1.0,
            "sma20": 90.0,
            "sma50": 80.0,
            "rsi14": 55.0,
            "volume_ratio": 1.0,
            "volatility": 2.0,
        },
    )

    result = scheduler.run_scan()

    assert result["recommendations"][0]["ticker"] == "SMOKE"
    assert store.read("recommendations")[0]["ticker"] == "SMOKE"
    assert store.read("alert_events") == []


def test_scan_does_not_generate_signals_from_demo_market_data(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    store.upsert(
        "portfolio_holdings",
        {"ticker": "SMOKE", "quantity": 1.0, "cost_basis": 90.0, "notes": None},
    )
    monkeypatch.setattr(scheduler, "scan_news", lambda tickers: [])
    monkeypatch.setattr(scheduler, "analyze_stored_news", lambda tickers, **_: [])
    monkeypatch.setattr(
        scheduler,
        "quote",
        lambda ticker: Quote(
            ticker=ticker,
            company_name=ticker,
            is_demo=True,
            price=100,
            previous_close=99,
            daily_change_pct=1,
            updated_at=datetime.now(timezone.utc),
        ),
    )
    monkeypatch.setattr(
        scheduler,
        "history",
        lambda ticker, timeframe: [
            Candle(
                time=1,
                is_demo=True,
                open=99,
                high=101,
                low=98,
                close=100,
                volume=1_000_000,
            )
        ],
    )

    result = scheduler.run_scan()

    assert result["recommendations"] == []
    assert store.read("recommendations") == []
    assert store.read("forecast_snapshots") == []
