import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.db import store
from app.models import AccuracyResponse, ForecastSnapshot
from app.services.market_data import history, quote

logger = logging.getLogger(__name__)


def save_forecast(ticker: str, recommendation: dict, price: float) -> None:
    store.upsert(
        "forecast_snapshots",
        {
            "id": str(uuid4()),
            "ticker": ticker,
            "action": recommendation["action"],
            "bias": recommendation["bias"],
            "confidence_score": recommendation["confidence_score"],
            "price_at_forecast": price,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "return_1d": None,
            "return_5d": None,
            "evaluated_1d": False,
            "evaluated_5d": False,
        },
    )


def accuracy() -> AccuracyResponse:
    snapshots = store.read("forecast_snapshots")
    for row in snapshots:
        created = datetime.fromisoformat(row["created_at"]).replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - created
        for horizon, days in (("1d", 1), ("5d", 5)):
            flag = f"evaluated_{horizon}"
            if row.get(flag) or age < timedelta(days=days):
                continue
            try:
                candles = history(row["ticker"], "6M")
                if any(candle.is_demo for candle in candles):
                    logger.warning(
                        "Skipping %s accuracy evaluation because market data is simulated",
                        row.get("ticker"),
                    )
                    continue
                target_date = created + timedelta(days=days)
                eligible = [
                    candle
                    for candle in candles
                    if datetime.fromtimestamp(candle.time, timezone.utc) >= target_date
                ]
                if not eligible:
                    continue
                current = eligible[0].close
                row[f"return_{horizon}"] = (
                    current / row["price_at_forecast"] - 1
                ) * 100
                row[flag] = True
                store.upsert("forecast_snapshots", row)
            except Exception:
                logger.exception(
                    "Could not evaluate %s forecast at %s",
                    row.get("ticker"),
                    row.get("created_at"),
                )
                continue
    evaluated_1d = [row for row in snapshots if row.get("evaluated_1d")]
    evaluated_5d = [row for row in snapshots if row.get("evaluated_5d")]

    def hit_rate(rows: list[dict], return_key: str) -> float | None:
        evaluated = [row for row in rows if row.get(return_key) is not None]
        if not evaluated:
            return None
        hits = sum(
            (
                (row["bias"] == "BULLISH" and row[return_key] > 0)
                or (row["bias"] == "BEARISH" and row[return_key] < 0)
                or (row["bias"] == "NEUTRAL" and abs(row[return_key]) <= 1)
            )
            for row in evaluated
        )
        return round(hits / len(evaluated) * 100, 1)

    return AccuracyResponse(
        hit_rate_1d=hit_rate(evaluated_1d, "return_1d"),
        hit_rate_5d=hit_rate(evaluated_5d, "return_5d"),
        evaluated_1d=len(evaluated_1d),
        evaluated_5d=len(evaluated_5d),
        snapshots=[
            ForecastSnapshot.model_validate(row)
            for row in sorted(snapshots, key=lambda item: item["created_at"], reverse=True)[:100]
        ],
    )
