"""Environment-driven application configuration for EchoFocus."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolves dynamically to <repo_root> (backend/app/core/config.py -> parents[3])
PROJECT_ROOT: Path = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EchoFocus"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"

    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    # Optional overrides; empty strings default cleanly under PROJECT_ROOT
    data_dir: str = ""
    models_dir: str = ""
    logs_dir: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_data_dir(self) -> Path:
        return Path(self.data_dir).resolve() if self.data_dir else PROJECT_ROOT / "data"

    @property
    def resolved_uploads_dir(self) -> Path:
        return self.resolved_data_dir / "uploads"

    @property
    def resolved_processed_dir(self) -> Path:
        return self.resolved_data_dir / "processed"

    @property
    def resolved_outputs_dir(self) -> Path:
        return self.resolved_data_dir / "outputs"

    @property
    def resolved_models_dir(self) -> Path:
        return Path(self.models_dir).resolve() if self.models_dir else PROJECT_ROOT / "models"

    @property
    def resolved_hf_cache_dir(self) -> Path:
        return self.resolved_models_dir / "hf_cache"

    @property
    def resolved_logs_dir(self) -> Path:
        return Path(self.logs_dir).resolve() if self.logs_dir else PROJECT_ROOT / "logs"

    def ensure_directories(self) -> None:
        """Create required local directories and keep Hugging Face cache inside the project."""
        for path in (
            self.resolved_uploads_dir,
            self.resolved_processed_dir,
            self.resolved_outputs_dir,
            self.resolved_models_dir,
            self.resolved_hf_cache_dir,
            self.resolved_logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

        # Keep future model downloads inside the project drive instead of C:\Users\<user>\.cache
        os.environ.setdefault("HF_HOME", str(self.resolved_hf_cache_dir))


@lru_cache
def get_settings() -> Settings:
    return Settings()