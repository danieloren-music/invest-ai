import hashlib
import logging
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import feedparser
import httpx

from app.db import store
from app.models import NewsArticle
from app.services.market_data import quote

logger = logging.getLogger(__name__)
RSS_FEEDS = {
    "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "TechCrunch": "https://techcrunch.com/feed/",
    "Yahoo Finance": "https://finance.yahoo.com/news/rssindex",
}
YAHOO_SEARCH_URL = "https://query1.finance.yahoo.com/v1/finance/search"
ALLOWED_FEED_HOSTS = {urlparse(url).hostname for url in RSS_FEEDS.values()}


def _article_id(url: str, title: str) -> str:
    return hashlib.sha256((url or title).encode("utf-8")).hexdigest()[:24]


def _safe_article_url(value: str) -> bool:
    if len(value) > 2048:
        return False
    try:
        parsed = urlparse(value)
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
            and parsed.port in (None, 443)
        )
    except ValueError:
        return False


def _parse_time(entry: Any) -> datetime:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        return datetime(
            parsed.tm_year,
            parsed.tm_mon,
            parsed.tm_mday,
            parsed.tm_hour,
            parsed.tm_min,
            parsed.tm_sec,
            tzinfo=timezone.utc,
        )
    return datetime.now(timezone.utc)


def scan_news(tickers: list[str]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for source, url in RSS_FEEDS.items():
        try:
            response = httpx.get(url, timeout=8, follow_redirects=False)
            response.raise_for_status()
            if urlparse(str(response.url)).hostname not in ALLOWED_FEED_HOSTS:
                logger.warning("RSS feed redirected to an unapproved host: %s", source)
                continue
            feed = feedparser.parse(response.text)
            for entry in feed.entries[:20]:
                title = str(entry.get("title", "")).strip()
                link = str(entry.get("link", "")).strip()
                if title and link and _safe_article_url(link):
                    entries.append(
                        {
                            "id": _article_id(link, title),
                            "title": title,
                            "url": link,
                            "source": source,
                            "published_at": _parse_time(entry).isoformat(),
                            "summary": str(entry.get("summary", ""))[:1000],
                        }
                    )
        except Exception:
            logger.warning("News feed %s failed; continuing scan", source, exc_info=True)
    for ticker in tickers:
        try:
            response = httpx.get(
                YAHOO_SEARCH_URL,
                params={"q": ticker, "newsCount": 8},
                headers={"User-Agent": "PortfolioPulseAI/1.0"},
                timeout=8,
                follow_redirects=False,
            )
            response.raise_for_status()
            if urlparse(str(response.url)).hostname != "query1.finance.yahoo.com":
                logger.warning("Yahoo Finance news returned an unapproved host.")
                continue
            for content in response.json().get("news", [])[:8]:
                title = str(content.get("title", "")).strip()
                link = str(content.get("link", "")).strip()
                if not title or not link or not _safe_article_url(link):
                    continue
                raw_date = content.get("providerPublishTime")
                try:
                    published_at = (
                        datetime.fromtimestamp(int(raw_date), timezone.utc)
                        if raw_date
                        else datetime.now(timezone.utc)
                    )
                except (TypeError, ValueError, OSError):
                    try:
                        published_at = datetime.fromisoformat(
                            str(raw_date).replace("Z", "+00:00")
                        ).astimezone(timezone.utc)
                    except ValueError:
                        published_at = datetime.now(timezone.utc)
                entries.append(
                    {
                        "id": _article_id(link, title),
                        "title": title,
                        "url": link,
                        "source": str(content.get("publisher") or "Yahoo Finance"),
                        "published_at": published_at.isoformat(),
                        "summary": str(content.get("summary", ""))[:1000],
                        "ticker_hint": ticker,
                    }
                )
        except Exception:
            logger.warning("Yahoo Finance news failed for %s", ticker, exc_info=True)
    seen = {row["id"] for row in store.read("news_articles")}
    saved = []
    for item in entries:
        if item["id"] in seen:
            continue
        store.upsert(
            "news_articles",
            {
                **item,
                "affected_tickers": [],
                "category": "sector",
                "sentiment_score": 0.0,
                "impact_score": 0.0,
                "time_horizon": "short_term",
                "causal_thesis": "Awaiting analysis.",
                "key_risks": [],
            },
        )
        saved.append(item)
    return saved


def analyze_stored_news(
    tickers: list[str],
    limit: int = 80,
) -> list[dict[str, Any]]:
    from app.services.ai_analyzer import analyze_news

    articles = store.read("news_articles")
    analyzed = []
    for article in sorted(articles, key=lambda row: row.get("published_at", ""), reverse=True)[:limit]:
        if article.get("causal_thesis") != "Awaiting analysis.":
            continue
        try:
            analysis = analyze_news(article, tickers)
            article.update(analysis.model_dump())
            store.upsert("news_articles", article)
            analyzed.append(article)
        except Exception:
            logger.exception("Could not analyze news article %s", article.get("id"))
    return analyzed


def list_news(ticker: str | None = None) -> list[dict[str, Any]]:
    articles = store.read("news_articles")
    if ticker:
        symbol = ticker.upper()
        articles = [
            item
            for item in articles
            if symbol in item.get("affected_tickers", []) or item.get("ticker_hint") == symbol
        ]
    return sorted(articles, key=lambda row: row.get("published_at", ""), reverse=True)[:100]
