import logging
import ipaddress
import hmac
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.config import get_settings
from app.db import store
from app.models import (
    AlertAction,
    AlertEvent,
    AlertSettings,
    AlertType,
    Holding,
    HoldingInput,
    PortfolioResponse,
    PushSubscriptionInput,
    TickerSearchResult,
    WatchlistInput,
)
from app.scheduler import run_scan, start_scheduler, stop_scheduler
from app.services.alerting import alert_settings, save_alert_settings, subscription_id
from app.services.backtester import accuracy
from app.services.market_data import history, quote, search_tickers
from app.services.news_scanner import list_news

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
SEEDS = [
    {"ticker": "NVDA", "quantity": 12, "cost_basis": 118.50, "notes": "AI infrastructure"},
    {"ticker": "NBIS", "quantity": 35, "cost_basis": 31.20, "notes": "AI cloud"},
    {"ticker": "SOUN", "quantity": 50, "cost_basis": 9.40, "notes": "Voice AI"},
    {"ticker": "RR", "quantity": 100, "cost_basis": 2.15, "notes": "Robotics"},
    {"ticker": "MSFT", "quantity": 4, "cost_basis": 410.00, "notes": "Cloud and AI"},
]
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def _add_security_headers(response: Response) -> Response:
    response.headers.update(SECURITY_HEADERS)
    return response


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not store.read("portfolio_holdings"):
        for holding in SEEDS:
            store.upsert("portfolio_holdings", holding)
    if not get_settings().is_vercel_serverless:
        start_scheduler()
    yield
    if not get_settings().is_vercel_serverless:
        stop_scheduler()


app = FastAPI(title="Portfolio Pulse", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().frontend_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def local_only_access(request: Request, call_next):
    settings = get_settings()
    if settings.is_vercel_serverless:
        if not settings.vercel_deployment_protected:
            return _add_security_headers(
                JSONResponse(
                    status_code=503,
                    content={
                        "detail": "Enable Vercel Deployment Protection before exposing this API."
                    },
                )
            )
    else:
        client_host = request.client.host if request.client else ""
        try:
            remote = ipaddress.ip_address(client_host)
            if isinstance(remote, ipaddress.IPv6Address) and remote.ipv4_mapped:
                remote = remote.ipv4_mapped
        except ValueError:
            return _add_security_headers(
                JSONResponse(
                    status_code=403,
                    content={"detail": "Local access only."},
                )
            )
        if not remote.is_loopback:
            return _add_security_headers(
                JSONResponse(
                    status_code=403,
                    content={"detail": "Local access only."},
                )
            )
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") not in settings.frontend_origins:
        return _add_security_headers(
            JSONResponse(
                status_code=403,
                content={"detail": "Origin is not allowed."},
            )
        )
    return _add_security_headers(await call_next(request))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/api/portfolio", response_model=PortfolioResponse)
def get_portfolio() -> PortfolioResponse:
    rows = store.read("portfolio_holdings")
    if rows:
        with ThreadPoolExecutor(max_workers=min(5, len(rows))) as executor:
            markets = list(executor.map(quote, (row["ticker"] for row in rows)))
    else:
        markets = []
    holdings = []
    total_value = 0.0
    total_basis = 0.0
    todays_pl = 0.0
    recommendations = (
        {
            row["ticker"]: row.get("action", "HOLD")
            for row in store.read("recommendations")
        }
        if rows
        else {}
    )
    for row, market in zip(rows, markets):
        value = market.price * float(row["quantity"])
        basis = float(row["cost_basis"]) * float(row["quantity"])
        total_value += value
        total_basis += basis
        todays_pl += (market.price - market.previous_close) * float(row["quantity"])
        holdings.append(
            Holding.model_validate(
                {
                **row,
                "company_name": market.company_name,
                "is_demo": market.is_demo,
                "current_price": market.price,
                "daily_change_pct": market.daily_change_pct,
                "total_value": value,
                "unrealized_pl": value - basis,
                "unrealized_pl_pct": (value / basis - 1) * 100 if basis else 0,
                "allocation_pct": 0,
                "signal": recommendations.get(row["ticker"], "HOLD"),
                }
            )
        )
    for holding in holdings:
        holding.allocation_pct = (
            holding.total_value / total_value * 100 if total_value else 0
        )
    return PortfolioResponse(
        holdings=holdings,
        total_value=total_value,
        unrealized_pl=total_value - total_basis,
        todays_pl=todays_pl,
    )


@app.post("/api/portfolio", response_model=dict)
def add_holding(payload: HoldingInput) -> dict:
    ticker = payload.ticker.upper().strip()
    if any(row["ticker"] == ticker for row in store.read("portfolio_holdings")):
        raise HTTPException(status_code=409, detail=f"{ticker} is already in the portfolio.")
    store.upsert("portfolio_holdings", {**payload.model_dump(), "ticker": ticker})
    return {"status": "created", "ticker": ticker}


@app.put("/api/portfolio/{ticker}", response_model=dict)
def update_holding(ticker: str, payload: HoldingInput) -> dict:
    symbol = ticker.upper()
    if symbol != payload.ticker.upper():
        raise HTTPException(status_code=400, detail="Ticker cannot be changed while editing.")
    if not any(row["ticker"] == symbol for row in store.read("portfolio_holdings")):
        raise HTTPException(status_code=404, detail=f"{symbol} was not found.")
    store.upsert("portfolio_holdings", {**payload.model_dump(), "ticker": symbol})
    return {"status": "updated", "ticker": symbol}


@app.delete("/api/portfolio/{ticker}", response_model=dict)
def delete_holding(ticker: str) -> dict:
    symbol = ticker.upper()
    if not store.delete("portfolio_holdings", symbol):
        raise HTTPException(status_code=404, detail=f"{symbol} was not found.")
    return {"status": "deleted", "ticker": symbol}


@app.get("/api/quote/{ticker}")
def get_quote(ticker: str) -> dict:
    return quote(ticker).model_dump(mode="json")


@app.get("/api/history/{ticker}")
def get_history(
    ticker: str,
    timeframe: str = Query(default="1M", pattern="^(1D|5D|1M|6M|1Y)$"),
) -> list[dict]:
    return [candle.model_dump() for candle in history(ticker, timeframe)]


@app.get("/api/news")
def get_news(ticker: str | None = None) -> list[dict]:
    return list_news(ticker)


@app.get("/api/tickers/search", response_model=list[TickerSearchResult])
def search_ticker_results(
    q: str = Query(min_length=2, max_length=50),
) -> list[TickerSearchResult]:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=422,
            detail="Search query must contain at least 2 non-space characters.",
        )
    try:
        return search_tickers(query)
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Global ticker search failed.", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail="Ticker search is temporarily unavailable.",
        ) from exc


@app.get("/api/recommendations")
def get_recommendations(ticker: str | None = None) -> list[dict]:
    recommendations = store.read("recommendations")
    if ticker:
        recommendations = [
            row for row in recommendations if row["ticker"] == ticker.upper()
        ]
    return recommendations


@app.post("/api/scan/run")
def scan_now() -> dict:
    try:
        return run_scan()
    except Exception as exc:
        logger.exception("Manual intelligence scan failed")
        raise HTTPException(
            status_code=502,
            detail="Scan failed. Check backend logs for details.",
        ) from exc


@app.get("/api/cron/scan", include_in_schema=False)
def scheduled_scan(request: Request) -> dict:
    secret = get_settings().cron_secret
    if not secret:
        raise HTTPException(
            status_code=503,
            detail="Scheduled scans are not configured.",
        )
    if not hmac.compare_digest(
        request.headers.get("authorization", ""),
        f"Bearer {secret}",
    ):
        raise HTTPException(status_code=401, detail="Invalid cron authorization.")
    try:
        return run_scan()
    except Exception as exc:
        logger.exception("Scheduled intelligence scan failed")
        raise HTTPException(
            status_code=502,
            detail="Scheduled scan failed. Check backend logs for details.",
        ) from exc


@app.get("/api/accuracy")
def get_accuracy() -> dict:
    return accuracy().model_dump(mode="json")


@app.get("/api/alerts", response_model=list[AlertEvent])
def get_alerts(
    ticker: str | None = None,
    alert_type: AlertType | None = None,
    unread_only: bool = False,
) -> list[AlertEvent]:
    records = sorted(
        store.read("alert_events"),
        key=lambda item: item["created_at"],
        reverse=True,
    )
    if ticker:
        symbol = ticker.upper()
        records = [
            item
            for item in records
            if symbol in item.get("affected_tickers", [])
            or item.get("ticker") == symbol
        ]
    if alert_type:
        records = [item for item in records if item["type"] == alert_type]
    if unread_only:
        records = [item for item in records if not item.get("read_at")]
    return [AlertEvent.model_validate(item) for item in records[:200]]


@app.patch("/api/alerts/{alert_id}", response_model=AlertEvent)
def update_alert(alert_id: str, action: AlertAction) -> AlertEvent:
    record = next(
        (item for item in store.read("alert_events") if item["id"] == alert_id),
        None,
    )
    if not record:
        raise HTTPException(status_code=404, detail="Alert not found.")
    now = datetime.now(timezone.utc)
    if action.action == "read":
        record["read_at"] = now.isoformat()
    elif action.action == "snooze":
        record["snoozed_until"] = (
            now + timedelta(minutes=action.snooze_minutes)
        ).isoformat()
    elif action.action == "unsnooze":
        record["snoozed_until"] = None
    elif action.action == "mute_ticker":
        if not record.get("ticker"):
            raise HTTPException(status_code=400, detail="This alert has no single ticker.")
        settings = alert_settings()
        if record["ticker"] not in settings.muted_tickers:
            settings.muted_tickers.append(record["ticker"])
            save_alert_settings(settings)
    elif action.action == "mute_rule":
        settings = alert_settings()
        if record["dedupe_key"] not in settings.muted_rules:
            settings.muted_rules.append(record["dedupe_key"])
            save_alert_settings(settings)
    store.upsert("alert_events", record)
    return AlertEvent.model_validate(record)


@app.get("/api/alerts/settings", response_model=AlertSettings)
def get_alert_settings() -> AlertSettings:
    return alert_settings()


@app.put("/api/alerts/settings", response_model=AlertSettings)
def put_alert_settings(settings: AlertSettings) -> AlertSettings:
    settings.muted_tickers = list(
        dict.fromkeys(ticker.strip().upper() for ticker in settings.muted_tickers)
    )
    return save_alert_settings(settings)


@app.get("/api/watchlist")
def get_watchlist() -> list[dict]:
    return sorted(store.read("watchlist"), key=lambda item: item["ticker"])


@app.post("/api/watchlist", response_model=dict)
def add_watchlist(payload: WatchlistInput) -> dict:
    if any(row["ticker"] == payload.ticker for row in store.read("watchlist")):
        raise HTTPException(
            status_code=409,
            detail=f"{payload.ticker} is already on the watchlist.",
        )
    store.upsert("watchlist", payload.model_dump())
    return {"status": "created", "ticker": payload.ticker}


@app.delete("/api/watchlist/{ticker}", response_model=dict)
def remove_watchlist(ticker: str) -> dict:
    symbol = ticker.upper()
    if not store.delete("watchlist", symbol):
        raise HTTPException(status_code=404, detail="Ticker not found on watchlist.")
    return {"status": "deleted", "ticker": symbol}


@app.get("/api/push/config")
def get_push_config() -> dict:
    config = get_settings()
    enabled = bool(config.push_vapid_public_key and config.push_vapid_private_key)
    return {
        "enabled": enabled,
        "public_key": config.push_vapid_public_key if enabled else None,
    }


@app.post("/api/push/subscribe", response_model=dict)
def add_push_subscription(payload: PushSubscriptionInput) -> dict:
    config = get_settings()
    if not (config.push_vapid_public_key and config.push_vapid_private_key):
        raise HTTPException(status_code=503, detail="Web Push is not configured.")
    identifier = subscription_id(payload.endpoint)
    store.upsert(
        "push_subscriptions",
        {
            "id": identifier,
            "endpoint": payload.endpoint,
            "keys": payload.keys.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    return {"status": "subscribed", "subscription_id": identifier}


@app.delete("/api/push/subscribe/{identifier}", response_model=dict)
def remove_push_subscription(identifier: str) -> dict:
    if not store.delete("push_subscriptions", identifier):
        raise HTTPException(status_code=404, detail="Push subscription not found.")
    return {"status": "unsubscribed"}
