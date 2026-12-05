import logging
from datetime import date, datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.db import store
from app.models import AlertSettings, AlertSeverity, AlertType, Quote
from app.services.alerting import alert_settings, create_alert
from app.services.ai_analyzer import recommend
from app.services.backtester import save_forecast
from app.services.market_data import history, quote, technicals
from app.services.news_scanner import analyze_stored_news, scan_news

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler(daemon=True)
BENCHMARKS = ["^GSPC", "^IXIC", "SOXX"]


def _record_recommendation_alert(
    ticker: str, recommendation: dict, settings: AlertSettings
) -> bool:
    confidence = recommendation["confidence_score"]
    if confidence < settings.min_confidence:
        return False
    action = recommendation["action"]
    if action in ("STRONG_BUY", "ACCUMULATE"):
        alert_type: AlertType = "BUY_OPPORTUNITY"
        impact = confidence / 10
    elif action in ("TRIM", "SELL"):
        alert_type = "SELL_OR_TRIM"
        impact = -confidence / 10
    else:
        return False
    return create_alert(
        alert_type=alert_type,
        ticker=ticker,
        affected_tickers=[ticker],
        title=f"{action.replace('_', ' ')} signal for {ticker}",
        message=f"{recommendation['bias'].title()} setup · {confidence}% confidence.",
        why_it_matters=recommendation["reasoning"],
        impact_score=impact,
        confidence_score=confidence,
        severity="HIGH" if confidence >= 85 else "MEDIUM",
        source="Portfolio Pulse signal",
        dedupe_key=f"signal:{ticker}:{alert_type}",
    ) is not None


def _record_technical_alerts(
    ticker: str,
    market: Quote,
    metrics: dict[str, float | None],
    settings: AlertSettings,
) -> int:
    created = 0
    volume_ratio = metrics.get("volume_ratio")
    if volume_ratio is not None and volume_ratio >= settings.volume_ratio_threshold:
        severity: AlertSeverity = (
            "HIGH"
            if volume_ratio >= settings.volume_ratio_threshold * 1.5
            else "MEDIUM"
        )
        created += int(
            create_alert(
                alert_type="WATCH_OUT",
                ticker=ticker,
                affected_tickers=[ticker],
                title=f"Unusual volume in {ticker}",
                message=f"Trading volume is {volume_ratio:.1f}× its recent average.",
                why_it_matters=(
                    "A volume spike can confirm a move or signal a catalyst; "
                    "check price direction and news."
                ),
                impact_score=2.0,
                confidence_score=65,
                severity=severity,
                source="Market technicals",
                dedupe_key=f"volume:{ticker}",
            )
            is not None
        )

    rsi = metrics.get("rsi14")
    if rsi is not None and (rsi <= 30 or rsi >= 75):
        state = "oversold" if rsi <= 30 else "overbought"
        created += int(
            create_alert(
                alert_type="WATCH_OUT",
                ticker=ticker,
                affected_tickers=[ticker],
                title=f"{ticker} RSI is {state}",
                message=f"RSI (14) is {rsi:.0f}.",
                why_it_matters=(
                    "Extreme momentum can precede a reversal, but is not "
                    "a timing signal by itself."
                ),
                impact_score=3.0 if rsi <= 30 else -3.0,
                confidence_score=60,
                severity="MEDIUM",
                source="Market technicals",
                dedupe_key=f"rsi:{ticker}:{state}",
            )
            is not None
        )

    for period, level in (
        ("20-day", metrics.get("sma20")),
        ("50-day", metrics.get("sma50")),
    ):
        if level is None or level <= 0 or abs(market.price - level) / level > 0.01:
            continue
        direction = "support" if market.price >= level else "resistance"
        created += int(
            create_alert(
                alert_type="WATCH_OUT",
                ticker=ticker,
                affected_tickers=[ticker],
                title=f"{ticker} is testing its {period} trend level",
                message=f"Price is near the {period} moving average at ${level:.2f}.",
                why_it_matters=(
                    f"The {period} average may act as {direction}; watch for "
                    "confirmation rather than assuming a reversal."
                ),
                impact_score=2.0 if direction == "support" else -2.0,
                confidence_score=65,
                severity="MEDIUM",
                source="Market technicals",
                dedupe_key=f"level:{ticker}:{period}",
            )
            is not None
        )

    earnings_date = market.earnings_date
    if earnings_date:
        try:
            days_until_earnings = (
                date.fromisoformat(earnings_date[:10]) - date.today()
            ).days
        except ValueError:
            days_until_earnings = -1
        if 0 <= days_until_earnings <= settings.earnings_lookahead_days:
            created += int(
                create_alert(
                    alert_type="WATCH_OUT",
                    ticker=ticker,
                    affected_tickers=[ticker],
                    title=f"{ticker} earnings in {days_until_earnings} day(s)",
                    message=f"Upcoming reported earnings date: {earnings_date}.",
                    why_it_matters=(
                        "Earnings can create overnight price gaps; review "
                        "exposure and event risk."
                    ),
                    impact_score=1.0,
                    confidence_score=90,
                    severity="HIGH",
                    source="Yahoo Finance fundamentals",
                    dedupe_key=f"earnings:{ticker}:{earnings_date[:10]}",
                )
                is not None
            )
    return created


def _record_news_alerts(articles: list[dict], monitored: list[str], settings: AlertSettings) -> int:
    created = 0
    for article in articles:
        impact = float(article.get("impact_score", 0))
        if abs(impact) < settings.min_impact:
            continue
        confidence = min(95, 55 + int(abs(impact) * 4))
        if confidence < settings.min_confidence:
            continue
        affected = [
            ticker
            for ticker in article.get("affected_tickers", [])
            if ticker in monitored
        ]
        created += int(
            create_alert(
                alert_type="WATCH_OUT",
                ticker=affected[0] if affected else None,
                affected_tickers=affected,
                title=article["title"],
                message=f"High-impact {article['category']} story · score {impact:+.1f}.",
                why_it_matters=article["causal_thesis"],
                impact_score=impact,
                confidence_score=confidence,
                severity="HIGH" if abs(impact) >= 7 else "MEDIUM",
                source=article["source"],
                dedupe_key=f"news:{article['id']}",
            )
            is not None
        )
    return created


def _record_sentiment_reversals(
    articles: list[dict], monitored: list[str]
) -> int:
    created = 0
    for ticker in monitored:
        recent = sorted(
            [
                article
                for article in articles
                if ticker in article.get("affected_tickers", [])
                and abs(float(article.get("sentiment_score", 0))) >= 0.2
            ],
            key=lambda item: item.get("published_at", ""),
            reverse=True,
        )[:2]
        if len(recent) != 2:
            continue
        newest_score = float(recent[0]["sentiment_score"])
        previous_score = float(recent[1]["sentiment_score"])
        if newest_score * previous_score >= 0 or abs(newest_score - previous_score) < 0.6:
            continue
        created += int(
            create_alert(
                alert_type="WATCH_OUT",
                ticker=ticker,
                affected_tickers=[ticker],
                title=f"News sentiment shifted for {ticker}",
                message="Recent analyzed headlines have changed direction.",
                why_it_matters=(
                    "A sentiment reversal can change the catalyst picture; "
                    "review the linked stories and confirm against price action."
                ),
                impact_score=float(recent[0].get("impact_score", 0)),
                confidence_score=65,
                severity="MEDIUM",
                source="News sentiment",
                dedupe_key=f"sentiment:{ticker}:{recent[0]['id']}",
            )
            is not None
        )
    return created


def run_scan() -> dict:
    holdings = store.read("portfolio_holdings")
    watchlist = store.read("watchlist")
    tracked = list(dict.fromkeys([row["ticker"] for row in holdings + watchlist]))
    monitored = list(dict.fromkeys(tracked + BENCHMARKS))
    new_articles = scan_news(tracked)
    analysis_limit = 5 if get_settings().is_vercel_serverless else 80
    analyzed_articles = analyze_stored_news(monitored, limit=analysis_limit)
    settings = alert_settings()
    all_news = store.read("news_articles")
    alerts_created = _record_news_alerts(analyzed_articles, monitored, settings)
    alerts_created += _record_sentiment_reversals(all_news, monitored)
    recommendations = []

    for ticker in tracked:
        try:
            latest = quote(ticker)
            candles = history(ticker, "6M")
            if latest.is_demo or any(candle.is_demo for candle in candles):
                logger.warning(
                    "Skipping recommendation for %s because market data is simulated",
                    ticker,
                )
                continue
            metrics = technicals(ticker)
            related = [
                article
                for article in all_news
                if ticker in article.get("affected_tickers", [])
            ]
            recommendation = recommend(
                ticker,
                latest.price,
                metrics,
                related,
                {
                    "market_cap": latest.market_cap,
                    "pe_ratio": latest.pe_ratio,
                    "earnings_date": latest.earnings_date,
                    "analyst_target": latest.analyst_target,
                },
            )
            value = recommendation.model_dump(mode="json")
            store.upsert("recommendations", value)
            save_forecast(ticker, value, latest.price)
            recommendations.append(value)
            alerts_created += int(
                _record_recommendation_alert(ticker, value, settings)
            )
            alerts_created += _record_technical_alerts(
                ticker, latest, metrics, settings
            )
        except Exception:
            logger.exception("Scan analysis failed for %s; continuing", ticker)

    return {
        "scanned_tickers": monitored,
        "new_articles": len(new_articles),
        "analyzed_articles": len(analyzed_articles),
        "recommendations": recommendations,
        "alerts_created": alerts_created,
    }


def start_scheduler() -> None:
    if not scheduler.running:
        scheduler.add_job(
            run_scan,
            "date",
            run_date=datetime.now(timezone.utc) + timedelta(seconds=5),
            id="portfolio-pulse-startup-scan",
            replace_existing=True,
        )
        scheduler.add_job(
            run_scan,
            "interval",
            minutes=max(5, get_settings().scan_interval_minutes),
            id="portfolio-pulse-scan",
            replace_existing=True,
        )
        scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
