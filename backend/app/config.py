from __future__ import annotations

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "twiggy_genie_v1"
DEFAULT_DB_PATH = PROJECT_ROOT / "backend" / "twiggy_genie.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Twiggy Genie API"
    app_env: str = "development"
    debug: bool = False

    # Database: SQLite for local dev/test, PostgreSQL URL for production (e.g. Render/Neon/Supabase)
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    # Security / tokens
    secret_key: str = "dev-only-change-in-production-twiggy-genie-secret-key-2026"
    token_ttl_hours: int = 24
    eval_token_ttl_hours: int = 12
    confirmation_ttl_seconds: int = 300  # 5 minutes
    high_value_threshold_inr: int = 2000

    # Rate limiting (requests per minute per IP)
    rate_limit_rpm: int = 180
    eval_token_rpm: int = 60

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Dataset
    dataset_dir: str = str(DEFAULT_DATASET_DIR)

    # Order lifecycle simulator
    enable_order_simulator: bool = True
    order_step_seconds: int = 15

    # LLM provider (server-side only; never exposed to frontend)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]

    @property
    def normalized_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql://", 1)
        return url


settings = Settings()
