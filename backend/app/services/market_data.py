import logging
import math
import re
import threading
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import httpx
import yfinance as yf

from app.config import get_settings
from app.models import Candle, Quote, TickerSearchResult

logger = logging.getLogger(__name__)
YAHOO_SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"
_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = threading.Lock()
_CACHE_MAX_ENTRIES = 512
_TICKER_PATTERN = re.compile(r"[A-Z0-9.^=-]{1,12}")
_DEMO = {
    "NVDA": ("NVIDIA Corporation", 138.85, 137.72),
    "NBIS": ("Nebius Group N.V.", 39.64, 38.91),
    "SOUN": ("SoundHound AI, Inc.", 12.18, 12.04),
    "RR": ("Richtech Robotics Inc.", 2.64, 2.60),
    "MSFT": ("Microsoft Corporation", 430.53, 428.76),
    "^GSPC": ("S&P 500", 6040.0, 6012.0),
    "^IXIC": ("NASDAQ Composite", 19630.0, 19540.0),
    "SOXX": ("iShares Semiconductor ETF", 215.0, 212.0),
}


def _cached(key: str, ttl: int, fetch: Any) -> Any:
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < ttl:
            return cached[1]
    value = fetch()
    with _cache_lock:
        if key not in _cache and len(_cache) >= _CACHE_MAX_ENTRIES:
            _cache.pop(next(iter(_cache)))
        _cache[key] = (now, value)
    return value


def _clean(value: Any) -> float | None:
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def quote(ticker: str) -> Quote:
    symbol = ticker.upper()

    def fetch() -> Quote:
        try:
            ticker = yf.Ticker(symbol)
            if get_settings().is_vercel_serverless:
                frame = ticker.history(
                    period="5d",
                    interval="1d",
                    auto_adjust=True,
                    timeout=8,
                )
                closes = frame["Close"].dropna().tolist()
                price = _clean(closes[-1]) if closes else None
                previous = _clean(closes[-2]) if len(closes) > 1 else None
                details: dict[str, Any] = {}
            else:
                info = ticker.fast_info
                price = _clean(info.get("last_price"))
                previous = _clean(info.get("previous_close"))
                details = ticker.info if price and previous else {}
            if price and previous:
                earnings = details.get("earningsTimestamp")
                return Quote(
                    ticker=symbol,
                    company_name=details.get("longName") or details.get("shortName") or symbol,
                    price=price,
                    previous_close=previous,
                    daily_change_pct=(price / previous - 1) * 100,
                    market_cap=_clean(details.get("marketCap")),
                    pe_ratio=_clean(details.get("trailingPE")),
                    earnings_date=(
                        datetime.fromtimestamp(earnings, timezone.utc).date().isoformat()
                        if earnings
                        else None
                    ),
                    analyst_target=_clean(details.get("targetMeanPrice")),
                    currency=str(details.get("currency") or "USD"),
                    updated_at=datetime.now(timezone.utc),
                )
        except Exception:
            logger.warning("Yahoo Finance quote failed for %s; using local fallback", symbol, exc_info=True)
        name, price, previous = _DEMO.get(symbol, (symbol, 100.0, 99.0))
        return Quote(
            ticker=symbol,
            company_name=name,
            is_demo=True,
            price=price,
            previous_close=previous,
            daily_change_pct=(price / previous - 1) * 100,
            updated_at=datetime.now(timezone.utc),
        )

    return _cached(f"quote:{symbol}", 45, fetch)


def search_tickers(query: str) -> list[TickerSearchResult]:
    normalized_query = query.strip()
    if not 2 <= len(normalized_query) <= 50:
        raise ValueError("Ticker search query must contain 2 to 50 characters.")

    def fetch() -> list[TickerSearchResult]:
        response = httpx.get(
            YAHOO_SEARCH_URL,
            params={
                "q": normalized_query,
                "quotesCount": 10,
                "newsCount": 0,
            },
            headers={"User-Agent": "PortfolioPulse/1.0"},
            timeout=5,
            follow_redirects=False,
        )
        response.raise_for_status()
        if urlparse(str(response.url)).hostname != "query1.finance.yahoo.com":
            raise ValueError("Ticker search returned an unapproved host.")
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("quotes"), list):
            raise ValueError("Ticker search returned an invalid response.")

        results = []
        for item in payload["quotes"]:
            if not isinstance(item, dict):
                continue
            symbol = item.get("symbol")
            name = item.get("shortname") or item.get("longname")
            if (
                not isinstance(symbol, str)
                or not _TICKER_PATTERN.fullmatch(symbol.upper())
                or not isinstance(name, str)
                or not name.strip()
            ):
                continue
            exchange = item.get("exchange")
            quote_type = item.get("quoteType")
            results.append(
                TickerSearchResult(
                    ticker=symbol.upper(),
                    name=name.strip()[:200],
                    exchange=exchange[:64] if isinstance(exchange, str) else None,
                    quote_type=quote_type[:32] if isinstance(quote_type, str) else None,
                )
            )
        return results

    cache_key = normalized_query.casefold()
    return _cached(f"ticker-search:{cache_key}", 60, fetch)


def _indicator(values: list[float], period: int) -> float | None:
    return sum(values[-period:]) / period if len(values) >= period else None


def _rsi(values: list[float], period: int = 14) -> float | None:
    if len(values) <= period:
        return None
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, 0) for change in changes[-period:]]
    losses = [abs(min(change, 0)) for change in changes[-period:]]
    average_loss = sum(losses) / period
    average_gain = sum(gains) / period
    if average_loss == 0 and average_gain == 0:
        return 50.0
    if average_loss == 0:
        return 100.0
    relative_strength = average_gain / average_loss
    return 100 - 100 / (1 + relative_strength)


_PERIODS = {
    "1D": ("1d", "5m"),
    "5D": ("5d", "15m"),
    "1M": ("1mo", "1d"),
    "6M": ("6mo", "1d"),
    "1Y": ("1y", "1d"),
}


def history(ticker: str, timeframe: str = "1M") -> list[Candle]:
    symbol = ticker.upper()
    selected = timeframe.upper()
    if selected not in _PERIODS:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    period, interval = _PERIODS[selected]

    def fetch() -> list[Candle]:
        frame = yf.Ticker(symbol).history(
            period=period,
            interval=interval,
            auto_adjust=True,
            timeout=8,
        )
        if frame.empty:
            return _demo_history(symbol, selected)
        closes = [float(value) for value in frame["Close"].tolist()]
        result: list[Candle] = []
        for index, (stamp, row) in enumerate(frame.iterrows()):
            close_window = closes[: index + 1]
            utc_stamp = stamp.to_pydatetime()
            utc_stamp = (
                utc_stamp.astimezone(timezone.utc)
                if utc_stamp.tzinfo
                else utc_stamp.replace(tzinfo=timezone.utc)
            )
            result.append(
                Candle(
                    time=int(utc_stamp.timestamp()),
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row.get("Volume", 0) or 0),
                    sma20=_indicator(close_window, 20),
                    sma50=_indicator(close_window, 50),
                    rsi14=_rsi(close_window),
                )
            )
        return result

    try:
        return _cached(f"history:{symbol}:{selected}", 600, fetch)
    except Exception:
        logger.warning("Yahoo Finance history failed for %s", symbol, exc_info=True)
        return _demo_history(symbol, selected)


def _demo_history(ticker: str, timeframe: str) -> list[Candle]:
    _, price, _ = _DEMO.get(ticker, (ticker, 100.0, 99.0))
    count = {"1D": 78, "5D": 120, "1M": 30, "6M": 130, "1Y": 252}[timeframe]
    step = {"1D": 300, "5D": 900}.get(timeframe, 86400)
    now = int(time.time())
    return [
        Candle(
            time=now - (count - index) * step,
            is_demo=True,
            open=price * (0.96 + index / count * 0.035),
            high=price * (0.97 + index / count * 0.035),
            low=price * (0.95 + index / count * 0.035),
            close=price * (0.96 + index / count * 0.035),
            volume=1_000_000 + (index % 9) * 85_000,
            sma20=price * 0.975,
            sma50=price * 0.96,
            rsi14=52 + (index % 8),
        )
        for index in range(count)
    ]


def technicals(ticker: str) -> dict[str, float | None]:
    candles = history(ticker, "6M")
    closes = [candle.close for candle in candles]
    volumes = [candle.volume for candle in candles]
    current = closes[-1] if closes else quote(ticker).price
    previous = closes[-2] if len(closes) > 1 else current
    average_volume = _indicator(volumes, 20)
    return {
        "daily_return": (current / previous - 1) * 100 if previous else 0,
        "sma20": _indicator(closes, 20),
        "sma50": _indicator(closes, 50),
        "rsi14": _rsi(closes),
        "volume_ratio": (
            volumes[-1] / average_volume if average_volume and volumes else None
        ),
        "volatility": (
            (max(closes[-20:]) - min(closes[-20:])) / current * 100
            if len(closes) >= 20 and current
            else None
        ),
    }
