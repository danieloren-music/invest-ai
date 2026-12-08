from httpx import URL
from fastapi.testclient import TestClient

import app.main as main
import app.services.market_data as market_data
from app.db import store


def test_ticker_search_returns_valid_global_matches(monkeypatch):
    calls = []

    class Response:
        url = URL(market_data.YAHOO_SEARCH_URL)

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "quotes": [
                    {
                        "symbol": "ACME",
                        "shortname": "Acme Corporation",
                        "exchange": "NMS",
                        "quoteType": "EQUITY",
                    },
                    {"symbol": "bad symbol", "shortname": "Invalid"},
                    {"symbol": "TEST", "shortname": ""},
                ]
            }

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr(market_data.httpx, "get", fake_get)
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    response = client.get("/api/tickers/search?q=AcmeTest")

    assert response.status_code == 200
    assert response.json() == [
        {
            "ticker": "ACME",
            "name": "Acme Corporation",
            "exchange": "NMS",
            "quote_type": "EQUITY",
        }
    ]
    assert calls[0][0] == market_data.YAHOO_SEARCH_URL
    assert calls[0][1]["params"] == {
        "q": "AcmeTest",
        "quotesCount": 10,
        "newsCount": 0,
    }
    assert calls[0][1]["timeout"] == 5
    assert calls[0][1]["follow_redirects"] is False
    assert client.get("/api/tickers/search?q=AcmeTest").json() == response.json()
    assert len(calls) == 1


def test_ticker_search_rejects_too_short_queries_without_provider_call(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Invalid queries must not reach the search provider.")

    monkeypatch.setattr(market_data.httpx, "get", fail_if_called)
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    assert client.get("/api/tickers/search?q=%20%20").status_code == 422
    assert client.get("/api/tickers/search?q=A").status_code == 422


def test_ticker_search_rejects_provider_redirect_to_another_host(monkeypatch):
    class Response:
        url = URL("https://untrusted.example/search")

        def raise_for_status(self):
            return None

    monkeypatch.setattr(market_data.httpx, "get", lambda *args, **kwargs: Response())
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    response = client.get("/api/tickers/search?q=RedirectTest")

    assert response.status_code == 502
    assert response.json()["detail"] == "Ticker search is temporarily unavailable."


def test_recommendations_read_does_not_trigger_market_analysis(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "store.json")
    monkeypatch.setattr(
        main,
        "get_portfolio",
        lambda: (_ for _ in ()).throw(AssertionError("GET must not analyze the portfolio.")),
    )
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    assert client.get("/api/recommendations").json() == []
