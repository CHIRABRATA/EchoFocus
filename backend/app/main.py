"""FastAPI application entry point for EchoFocus."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.media import router as media_router
from app.core.config import get_settings
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize local directories and logging on startup."""
    settings = get_settings()
    settings.ensure_directories()
    logger = setup_logging(settings.log_level, settings.resolved_logs_dir)
    logger.info(
        "Starting %s v%s (%s) | data_dir=%s | models_dir=%s",
        settings.app_name,
        settings.app_version,
        settings.environment,
        settings.resolved_data_dir,
        settings.resolved_models_dir,
    )
    yield
    logger.info("Shutting down %s cleanly.", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the EchoFocus FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="Local-first AI audio-visual speech separation engine.",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(media_router, prefix="/api/v1")

    @app.get("/", tags=["System"])
    def root() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "tagline": "Don't just hear the room. Choose whose voice matters.",
            "health_endpoint": "/api/v1/health",
            "docs_endpoint": "/docs",
        }

    return app


app = create_app()
