from functools import lru_cache
import ipaddress
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    frontend_origin: str = "http://localhost:3000"
    data_file: Path = Path("./data/portfolio-pulse.json")
    scan_interval_minutes: int = 5
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_user_id: str = ""
    push_vapid_public_key: str = ""
    push_vapid_private_key: str = ""
    push_vapid_subject: str = "mailto:you@example.com"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @model_validator(mode="after")
    def validate_integrations(self) -> "Settings":
        if bool(self.supabase_url) != bool(self.supabase_service_role_key):
            raise ValueError(
                "Set both SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY, or leave both empty."
            )
        if bool(self.push_vapid_public_key) != bool(self.push_vapid_private_key):
            raise ValueError(
                "Set both PUSH_VAPID_PUBLIC_KEY and PUSH_VAPID_PRIVATE_KEY, or leave both empty."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
