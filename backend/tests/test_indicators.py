from app.services.market_data import _demo_history, _indicator, _rsi
from app.services.ai_analyzer import recommend


def test_sma_requires_full_period():
    assert _indicator([1, 2, 3], 2) == 2.5
    assert _indicator([1], 2) is None


def test_rsi_handles_monotonic_prices():
    assert _rsi(list(range(1, 20))) == 100


def test_rsi_returns_neutral_for_flat_prices():
    assert _rsi([100.0] * 20) == 50


def test_demo_history_is_marked_and_uses_requested_intraday_interval():
    day = _demo_history("NVDA", "1D")
    week = _demo_history("NVDA", "5D")

    assert day[0].is_demo and week[0].is_demo
    assert day[1].time - day[0].time == 300
    assert week[1].time - week[0].time == 900


def test_rsi_is_unavailable_without_period_of_changes():
    assert _rsi(list(range(10))) is None


def test_deterministic_recommendation_fallback_returns_valid_levels():
    recommendation = recommend(
        "NVDA",
        100,
        {"daily_return": 1.0, "sma20": 98, "sma50": 95, "rsi14": 55, "volume_ratio": 1.2},
        [],
    )
    assert recommendation.ticker == "NVDA"
    assert recommendation.target_low <= recommendation.target_high
    assert recommendation.disclaimer.startswith("Personal decision-support")
