from datetime import datetime, timezone
from typing import Literal

import re
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator, model_validator


class HoldingInput(BaseModel):
    ticker: str = Field(min_length=1, max_length=12)
    quantity: float = Field(gt=0, allow_inf_nan=False)
    cost_basis: float = Field(gt=0, allow_inf_nan=False)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        ticker = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9.^=-]{1,12}", ticker):
            raise ValueError("Ticker contains unsupported characters.")
        return ticker


class Holding(HoldingInput):
    ticker: str
    company_name: str
    is_demo: bool = False
    current_price: float
    daily_change_pct: float
    total_value: float
    unrealized_pl: float
    unrealized_pl_pct: float
    allocation_pct: float
    signal: str = "HOLD"


class PortfolioResponse(BaseModel):
    holdings: list[Holding]
    total_value: float
    unrealized_pl: float
    todays_pl: float


class Quote(BaseModel):
    ticker: str
    company_name: str
    is_demo: bool = False
    price: float
    previous_close: float
    daily_change_pct: float
    market_cap: float | None = None
    pe_ratio: float | None = None
    earnings_date: str | None = None
    analyst_target: float | None = None
    currency: str = "USD"
    updated_at: datetime


class TickerSearchResult(BaseModel):
    ticker: str
    name: str = Field(max_length=200)
    exchange: str | None = Field(default=None, max_length=64)
    quote_type: str | None = Field(default=None, max_length=32)


class Candle(BaseModel):
    time: int
    is_demo: bool = False
    open: float
    high: float
    low: float
    close: float
    volume: float
    sma20: float | None = None
    sma50: float | None = None
    rsi14: float | None = None


class NewsAnalysis(BaseModel):
    affected_tickers: list[str] = Field(default_factory=list)
    category: Literal["company", "sector", "macro", "geopolitics", "earnings"] = "sector"
    sentiment_score: float = Field(ge=-1, le=1, allow_inf_nan=False)
    impact_score: float = Field(ge=-10, le=10, allow_inf_nan=False)
    time_horizon: Literal["intraday", "short_term", "medium_term"] = "short_term"
    causal_thesis: str
    key_risks: list[str] = Field(default_factory=list)


class NewsArticle(NewsAnalysis):
    id: str
    title: str
    url: str
    source: str
    published_at: datetime


class Recommendation(BaseModel):
    ticker: str
    action: Literal["STRONG_BUY", "ACCUMULATE", "HOLD", "TRIM", "SELL"]
    confidence_score: int = Field(ge=0, le=100)
    bias: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    target_low: float = Field(gt=0, allow_inf_nan=False)
    target_high: float = Field(gt=0, allow_inf_nan=False)
    watch_price: float = Field(gt=0, allow_inf_nan=False)
    reasoning: str
    key_risks: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Personal decision-support research only; this is not licensed financial advice."
    )
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def validate_target_zone(self) -> "Recommendation":
        if self.target_low > self.target_high:
            raise ValueError("target_low must not exceed target_high.")
        return self


class ForecastSnapshot(BaseModel):
    id: str
    ticker: str
    action: str
    bias: str
    confidence_score: int
    price_at_forecast: float
    created_at: datetime
    return_1d: float | None = None
    return_5d: float | None = None
    evaluated_1d: bool = False
    evaluated_5d: bool = False


class AccuracyResponse(BaseModel):
    hit_rate_1d: float | None
    hit_rate_5d: float | None
    evaluated_1d: int
    evaluated_5d: int
    snapshots: list[ForecastSnapshot]


AlertType = Literal["BUY_OPPORTUNITY", "SELL_OR_TRIM", "WATCH_OUT"]
AlertSeverity = Literal["LOW", "MEDIUM", "HIGH"]


def _default_push_preferences() -> dict[AlertType, bool]:
    return {
        "BUY_OPPORTUNITY": True,
        "SELL_OR_TRIM": True,
        "WATCH_OUT": True,
    }


class AlertEvent(BaseModel):
    id: str
    type: AlertType
    severity: AlertSeverity
    ticker: str | None = None
    affected_tickers: list[str] = Field(default_factory=list)
    title: str
    message: str
    why_it_matters: str
    impact_score: float = Field(ge=-10, le=10, allow_inf_nan=False)
    confidence_score: int = Field(ge=0, le=100)
    source: str
    created_at: datetime
    read_at: datetime | None = None
    snoozed_until: datetime | None = None
    dedupe_key: str


class AlertSettings(BaseModel):
    min_confidence: int = Field(default=70, ge=0, le=100)
    min_impact: float = Field(default=5, ge=0, le=10, allow_inf_nan=False)
    volume_ratio_threshold: float = Field(default=2, ge=1, le=20, allow_inf_nan=False)
    earnings_lookahead_days: int = Field(default=7, ge=0, le=90)
    muted_tickers: list[str] = Field(default_factory=list, max_length=100)
    muted_rules: list[str] = Field(default_factory=list, max_length=200)
    push_enabled_by_type: dict[AlertType, bool] = Field(
        default_factory=_default_push_preferences
    )

    @field_validator("muted_tickers")
    @classmethod
    def normalize_muted_tickers(cls, values: list[str]) -> list[str]:
        normalized = [value.strip().upper() for value in values]
        if any(not re.fullmatch(r"[A-Z0-9.^=-]{1,12}", value) for value in normalized):
            raise ValueError("Muted tickers contain unsupported characters.")
        return list(dict.fromkeys(normalized))

    @field_validator("muted_rules")
    @classmethod
    def normalize_muted_rules(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]
        if any(not value or len(value) > 160 for value in normalized):
            raise ValueError("Muted rule keys must be between 1 and 160 characters.")
        return list(dict.fromkeys(normalized))


class AlertAction(BaseModel):
    action: Literal[
        "read", "snooze", "unsnooze", "mute_ticker", "mute_rule"
    ]
    snooze_minutes: int = Field(default=60, ge=5, le=10080)


class WatchlistInput(BaseModel):
    ticker: str = Field(min_length=1, max_length=12)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        ticker = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9.^=-]{1,12}", ticker):
            raise ValueError("Ticker contains unsupported characters.")
        return ticker


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=40, max_length=200)
    auth: str = Field(min_length=8, max_length=100)


class PushSubscriptionInput(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2048)
    keys: PushKeys

    @field_validator("endpoint")
    @classmethod
    def validate_push_endpoint(cls, value: str) -> str:
        parsed = urlsplit(value)
        hostname = (parsed.hostname or "").lower()
        allowed = (
            hostname == "fcm.googleapis.com"
            or hostname.endswith(".push.services.mozilla.com")
            or hostname.endswith(".notify.windows.com")
            or hostname == "web.push.apple.com"
        )
        if (
            parsed.scheme != "https"
            or parsed.port not in (None, 443)
            or parsed.username
            or parsed.password
            or parsed.fragment
            or not parsed.path
            or not allowed
        ):
            raise ValueError("Unsupported web push endpoint.")
        return value
