"""Application configuration via environment variables.

Secrets (JWT secret, provider API keys, database URL) are ONLY read from the
environment — never hardcoded, never logged (development rule 6).
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CP_", env_file=None, extra="ignore")

    app_name: str = "ai-chart-analyzer-backend"
    environment: str = "development"  # development | staging | production

    # --- database
    database_url: str = "sqlite:///./chartpulse.db"  # production: postgresql+psycopg://...

    # --- auth
    jwt_secret: str = "CHANGE-ME-via-CP_JWT_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 60 * 24
    min_password_length: int = 10
    max_password_length: int = 128

    # --- rate limiting (requests per minute per user/IP per bucket)
    rate_limit_default_per_minute: int = 120
    rate_limit_ai_per_minute: int = 10
    rate_limit_scanner_per_minute: int = 4
    rate_limit_auth_per_minute: int = 20
    redis_url: str | None = None  # optional distributed backend; in-memory fallback

    # --- AI providers (server-side keys; the app itself uses BYOK or this proxy)
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-20250514"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    ai_default_provider: str = "openai"
    ai_request_timeout_seconds: float = 45.0
    ai_max_evidence_bytes: int = 256_000

    # --- scanner limits
    scanner_max_symbols_per_request: int = 50
    scanner_min_interval_seconds: float = 1.0

    # --- push (FCM HTTP v1); disabled unless a service account is provided.
    # Provide it as inline JSON via CP_FCM_SERVICE_ACCOUNT_JSON or as a file
    # path via CP_FCM_SERVICE_ACCOUNT_FILE. The file/key never leaves the server.
    fcm_enabled: bool = False
    fcm_service_account_json: str | None = None
    fcm_service_account_file: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
