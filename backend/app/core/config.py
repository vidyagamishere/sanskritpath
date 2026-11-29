"""Environment-backed settings. Secrets stay in the process environment."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_file_encoding="utf-8")

    app_env: str = "development"
    app_name: str = "SanskritPath"
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173"
    dev_preview: bool = False
    git_sha: str = "dev"
    content_dir: str = ""

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_aud: str = "authenticated"
    database_url: str = ""

    hearts_max: int = 5
    hearts_regen_minutes: int = 30
    gems_heart_refill_cost: int = 10
    gems_streak_freeze_cost: int = 10
    streak_freeze_max: int = 2
    daily_goal_default: int = 20

    # Bodhan Indic-Speak is the Sanskrit provider. Google and Azure remain
    # available, but their public catalogs only have Hindi voices.
    tts_provider: str = "bodhan"
    tts_api_key: str = ""
    bodhan_api_key: str = ""
    tts_language: str = "sa"
    tts_voice: str = ""
    tts_azure_region: str = ""
    tts_audio_bucket: str = "audio"
    tts_speaking_rate: float = 0.92
    tts_slow_rate: float = 0.75

    log_level: str = "INFO"
    sentry_dsn: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def preview_enabled(self) -> bool:
        return self.dev_preview and self.app_env == "development" and not self.supabase_configured


@lru_cache
def get_settings() -> Settings:
    return Settings()
