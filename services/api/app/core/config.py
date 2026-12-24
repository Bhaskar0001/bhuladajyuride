from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    database_url: str = (
        "postgresql+psycopg://bhuladajyu:change_me_local_only@localhost:5432/bhuladajyu"
    )
    file_vault_dir: str = "./vault"

    # Secrets — must be set in .env before auth/file features run (never hardcoded)
    file_signing_secret: str = ""
    otp_encryption_key: str = ""
    admin_session_secret: str = ""
    firebase_project_id: str = ""

    # Runtime feature flags & operational defaults (no fake business data)
    shared_seat_enabled: bool = False
    support_phone: str = ""
    policy_version: str = ""
    offer_timeout_sec: int = 45
    search_timeout_sec: int = 180
    driver_stale_sec: int = 180
    passenger_no_show_wait_min: int = 10

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
