from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HR/Ed Tech API"
    environment: str = "local"
    api_v1_prefix: str = "/api/v1"

    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    aiai_api_key: str = ""

    ai_default_provider: str = "aiai"
    ai_cors_origins: str = "http://localhost:5273,https://localhost:5273"
    ai_timeout_seconds: float = 120.0
    ai_max_messages: int = 100
    ai_max_message_chars: int = 50_000
    ai_rate_limit_requests: int = 30
    ai_rate_limit_window_seconds: float = 60.0

    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    aiai_base_url: str = "https://api.aiai.by/v1"
    openrouter_site_url: str = "http://localhost:5273"
    openrouter_app_name: str = "Interview MVP"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/hrtech"
    database_pool_size: int = 5
    database_max_overflow: int = 2
    database_echo: bool = False

    resume_parse_concurrency: int = 1

    demo_mode: bool = False
    admin_user_ids: str = ""

    email_backend: str = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_start_tls: bool = True
    smtp_use_tls: bool = False
    email_from: str = "no-reply@sobes.pro"
    email_from_name: str = "Sobes Pro"
    email_timeout_seconds: float = 10.0

    consent_version: str = "2026-12"
    privacy_policy_url: str = "/privacy.html"
    terms_of_service_url: str = "/terms.html"

    google_client_id: str = ""
    telegram_client_id: str = ""
    telegram_client_secret: str = ""
    telegram_redirect_uri: str = "http://localhost:8000/api/v1/auth/telegram/callback"
    app_public_url: str = "https://localhost:5273"
    session_secret: str = "dev-session-secret-change-me"
    session_cookie_name: str = "session"
    session_ttl_days: int = 30
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.ai_cors_origins.split(",") if item.strip()]

    def api_key_for(self, provider: str) -> str:
        return str(getattr(self, f"{provider}_api_key", "") or "")


settings = Settings()
