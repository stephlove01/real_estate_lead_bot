"""Application settings loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "Real Estate Lead Bot"
    debug: bool = True

    database_url: str = "mysql+pymysql://username:password@localhost:3306/real_estate_leads"

    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    n8n_webhook_url: str = "http://localhost:5678/webhook"
    n8n_webhook_secret: str = ""

    ai_api_key: str = ""
    ai_base_url: str = ""
    ai_model: str = ""


settings = Settings()
