"""Application configuration using Pydantic Settings."""

from typing import cast

from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):  # type: ignore[misc]
    """
    Application settings loaded from environment variables.

    All settings can be overridden via .env file or environment variables.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Base URL for Aptoide API (parametrizable via .env)
    APTOIDE_API_BASE: AnyHttpUrl = cast(AnyHttpUrl, "https://ws75.aptoide.com/api/7")
    # Request timeouts in seconds
    HTTP_CONNECT_TIMEOUT: float = 5.0
    HTTP_READ_TIMEOUT: float = 10.0
    # Optional fallback scanning across wsXX hosts (disabled by default)
    ENABLE_WS_SCANNING: bool = False
    WS_SCAN_RANGE: str = "2-99"  # format "start-end"


settings = Settings()
