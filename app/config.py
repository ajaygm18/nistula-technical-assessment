from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import DEFAULT_ANTHROPIC_MODEL


class Settings(BaseSettings):
    anthropic_api_key: str | None = None
    anthropic_model: str = DEFAULT_ANTHROPIC_MODEL
    app_env: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

# using the standard practice of using same cached settings to reduce reload overhead.
# this is a habit of mine to do it in such projects.
@lru_cache
def get_settings() -> Settings:
    return Settings()
