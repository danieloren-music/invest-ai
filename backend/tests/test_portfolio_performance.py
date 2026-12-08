import threading
from datetime import datetime, timezone

from fastapi.testclient import TestClient

import app.main as main
from app.db import store
from app.models import Quote


def test_portfolio_fetches_market_quotes_concurrently(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "path", tmp_path / "portfolio.json")
    for ticker in ("AAA", "BBB"):
        store.upsert(
            "portfolio_holdings",
            {"ticker": ticker, "quantity": 1.0, "cost_basis": 8.0, "notes": None},
        )

    original_read = store.read
    read_tables = []

    def counted_read(table: str):
        read_tables.append(table)
        return original_read(table)

    monkeypatch.setattr(store, "read", counted_read)
    both_quotes_started = threading.Barrier(2)

    def fake_quote(ticker: str) -> Quote:
        both_quotes_started.wait(timeout=2)
        return Quote(
            ticker=ticker,
            company_name=ticker,
            price=10,
            previous_close=9,
            daily_change_pct=100 / 9,
            updated_at=datetime.now(timezone.utc),
        )

    monkeypatch.setattr(main, "quote", fake_quote)
    client = TestClient(main.app, client=("127.0.0.1", 1234))

    response = client.get("/api/portfolio")

    assert response.status_code == 200
    assert [holding["ticker"] for holding in response.json()["holdings"]] == [
        "AAA",
        "BBB",
    ]
    assert read_tables.count("recommendations") == 1
