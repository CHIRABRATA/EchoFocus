"""Health-check and local environment telemetry endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.hardware import inspect_system
from app.schemas.health import HealthResponse, StorageStatus

router = APIRouter(tags=["System"])
logger = logging.getLogger("echofocus.api.health")


@router.get("/health", response_model=HealthResponse)
def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return live backend readiness, hardware specs, and local storage status."""
    hardware, dependencies = inspect_system(settings.resolved_data_dir)
    storage = StorageStatus(
        uploads_ready=settings.resolved_uploads_dir.is_dir(),
        processed_ready=settings.resolved_processed_dir.is_dir(),
        outputs_ready=settings.resolved_outputs_dir.is_dir(),
        models_ready=settings.resolved_models_dir.is_dir(),
    )

    logger.debug(
        "Health check served | gpu=%s | ram_free=%.2fGB | disk_free=%.2fGB",
        hardware.gpu.name,
        hardware.ram_available_gb,
        hardware.disk_free_gb,
    )

    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        checkpoint="Checkpoint 2 - Video Upload & Audio-Video Sync",
        hardware=hardware,
        dependencies=dependencies,
        storage=storage,
    )