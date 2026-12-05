from datetime import datetime, timedelta, timezone

from app.db import store
from app.models import Candle
from app.services import backtester


def test_accuracy_does_not_score_simulated_market_history(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    created_at = datetime.now(timezone.utc) - timedelta(days=10)
    store.upsert(
        "forecast_snapshots",
        {
            "id": "forecast-1",
            "ticker": "NVDA",
            "action": "STRONG_BUY",
            "bias": "BULLISH",
            "confidence_score": 80,
            "price_at_forecast": 100,
            "created_at": created_at.isoformat(),
            "return_1d": None,
            "return_5d": None,
            "evaluated_1d": False,
            "evaluated_5d": False,
        },
    )
    monkeypatch.setattr(
        backtester,
        "history",
        lambda ticker, timeframe: [
            Candle(
                time=int(datetime.now(timezone.utc).timestamp()),
                is_demo=True,
                open=99,
                high=101,
                low=98,
                close=100,
                volume=1_000_000,
            )
        ],
    )

    result = backtester.accuracy()

    assert result.hit_rate_1d is None
    assert result.hit_rate_5d is None
    assert not result.snapshots[0].evaluated_1d
    assert not result.snapshots[0].evaluated_5d
