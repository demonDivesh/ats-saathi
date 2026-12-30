"""Environment-based application settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TAXONOMY_PATH = PROJECT_ROOT / "datasets" / "skills_taxonomy.json"


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ATS Saathi"
    app_env: str = "development"
    app_version: str = "1.0.0"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-change-in-production-min-32-chars",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 120

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    )

    database_url: str = "sqlite:///./ats_saathi_local.db"
    auto_create_tables: bool = True

    max_upload_size_mb: int = 5
    max_text_length_chars: int = 120000
    max_workers: int = 2
    analysis_cache_size: int = 64
    rate_limit_requests_per_minute: int = 120
    rate_limit_analyze_per_minute: int = 30

    taxonomy_path: str = str(DEFAULT_TAXONOMY_PATH)

    enable_semantic_model: bool = True
    semantic_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    min_free_memory_mb_for_semantic: int = 900
    enable_spacy: bool = True
    spacy_model_name: str = "en_core_web_sm"
    enable_ocr: bool = True

    ollama_enabled: bool = False
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    ollama_timeout_seconds: int = 20

    history_retention_days: int = 90

    @field_validator("max_upload_size_mb")
    @classmethod
    def clamp_upload_mb(cls, value: int) -> int:
        return max(1, min(value, 20))

    @field_validator("max_workers")
    @classmethod
    def clamp_workers(cls, value: int) -> int:
        return max(1, min(value, 8))

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
