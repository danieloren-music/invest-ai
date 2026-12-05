from httpx import URL

import app.services.news_scanner as news_scanner
from app.db import store
from app.services.news_scanner import _safe_article_url


def test_news_links_must_be_https_and_have_no_credentials():
    assert _safe_article_url("https://finance.example.com/story")
    assert not _safe_article_url("javascript:alert(1)")
    assert not _safe_article_url("http://finance.example.com/story")
    assert not _safe_article_url("https://user:password@finance.example.com/story")
    assert not _safe_article_url("https://finance.example.com:8443/story")


def test_yahoo_news_fetch_uses_fixed_host_and_bounded_timeout(monkeypatch, tmp_path):
    calls = []

    class Response:
        def __init__(self, url, *, text="", payload=None):
            self.url = URL(url)
            self.text = text
            self._payload = payload or {}

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        if url == news_scanner.YAHOO_SEARCH_URL:
            return Response(
                url,
                payload={
                    "news": [
                        {
                            "title": "NVDA reports growth",
                            "link": "https://finance.yahoo.com/news/nvda-growth",
                            "publisher": "Yahoo Finance",
                            "providerPublishTime": 1_700_000_000,
                        }
                    ]
                },
            )
        return Response(url)

    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    monkeypatch.setattr(news_scanner.httpx, "get", fake_get)

    result = news_scanner.scan_news(["NVDA"])

    yahoo_call = next(
        call for call in calls if call[0] == news_scanner.YAHOO_SEARCH_URL
    )
    assert yahoo_call[1]["timeout"] == 8
    assert yahoo_call[1]["follow_redirects"] is False
    assert result[0]["ticker_hint"] == "NVDA"
    assert result[0]["source"] == "Yahoo Finance"
