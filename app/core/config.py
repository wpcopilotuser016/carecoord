"""Application settings — reads from environment / .env file."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App
    app_name: str = "CareCoord – Intelligent Referral Management"
    version: str = "1.0.0"
    env: str = "development"
    debug: bool = True

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Security
    secret_key: str = "carecoord-dev-secret-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Database (SQLite default — portable, zero config)
    database_url: str = "sqlite:///./carecoord.db"

    # LLM Gateway
    llmgw_api_key: str = os.getenv("LLMGW_API_KEY", "")
    llmgw_base_url: str = os.getenv("LLMGW_BASE_URL", "https://llmgw-wp.tekstac.com")
    llmgw_model: str = os.getenv("LLMGW_MODEL", "global.anthropic.claude-sonnet-4-6")

    # CORS
    cors_origins: list = ["http://localhost:3000", "http://localhost:5173", "http://localhost:8000"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
