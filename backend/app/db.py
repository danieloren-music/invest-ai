import json
import logging
import threading
from pathlib import Path
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)
_lock = threading.RLock()
_TABLE_KEYS = {
    "portfolio_holdings": "ticker",
    "news_articles": "id",
    "forecast_snapshots": "id",
    "recommendations": "ticker",
    "alert_events": "id",
    "alert_settings": "id",
    "watchlist": "ticker",
    "push_subscriptions": "id",
}


class Store:
    """JSON-backed local store with an opt-in Supabase implementation."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.path: Path = self.settings.data_file
        self._client: Any = None

    def _supabase(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.settings.supabase_enabled:
            return None
        if not self.settings.supabase_user_id:
            raise RuntimeError(
                "SUPABASE_USER_ID is required when Supabase is configured."
            )
        from supabase import create_client

        self._client = create_client(
            self.settings.supabase_url,
            self.settings.supabase_service_role_key,
        )
        return self._client

    def _read_json(self) -> dict[str, list[dict[str, Any]]]:
        if not self.path.exists():
            return {}
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, json.JSONDecodeError):
            logger.exception("Could not read local data file %s", self.path)
            raise

    def read(self, table: str) -> list[dict[str, Any]]:
        client = self._supabase()
        if client:
            response = (
                client.table(table)
                .select("*")
                .eq("owner_id", self.settings.supabase_user_id)
                .execute()
            )
            return list(response.data or [])
        with _lock:
            return self._read_json().get(table, [])

    def upsert(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        key = _TABLE_KEYS[table]
        client = self._supabase()
        if client:
            stored = {**record, "owner_id": self.settings.supabase_user_id}
            response = client.table(table).upsert(stored).execute()
            return dict(response.data[0]) if response.data else stored
        with _lock:
            data = self._read_json()
            rows = data.setdefault(table, [])
            rows[:] = [row for row in rows if row.get(key) != record.get(key)]
            rows.append(record)
            self._write_json(data)
        return record

    def delete(self, table: str, value: str) -> bool:
        key = _TABLE_KEYS[table]
        client = self._supabase()
        if client:
            response = (
                client.table(table)
                .delete()
                .eq("owner_id", self.settings.supabase_user_id)
                .eq(key, value)
                .select(key)
                .execute()
            )
            return bool(response.data)
        with _lock:
            data = self._read_json()
            rows = data.get(table, [])
            remaining = [row for row in rows if row.get(key) != value]
            data[table] = remaining
            self._write_json(data)
            return len(rows) != len(remaining)

    def _write_json(self, data: dict[str, list[dict[str, Any]]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        temp_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        temp_path.replace(self.path)


store = Store()
