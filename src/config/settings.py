"""Configuration settings for Account Intelligence Monitor."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "Account Intelligence Monitor"
    app_env: str = "development"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./account_intel.db"

    # Fireflies.ai API
    fireflies_api_key: str = ""
    fireflies_webhook_secret: str = ""

    # Slack Configuration
    slack_bot_token: str = ""
    slack_signing_secret: str = ""
    slack_app_token: str = ""  # For Socket Mode
    slack_channel_id: str = ""  # #das-leadership-intel channel ID

    # AI Provider (Claude/Anthropic)
    anthropic_api_key: str = ""

    # Dashboard
    dashboard_password: str = "das-intel-2024"  # Default, should be changed
    dashboard_host: str = "0.0.0.0"
    dashboard_port: int = 8501
    dashboard_base_url: str = "http://localhost:8501"

    # Scheduler
    daily_digest_hour: int = 8  # 8 AM EST
    daily_digest_minute: int = 0
    call_processing_interval_minutes: int = 15

    # Timezone
    timezone: str = "America/New_York"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
