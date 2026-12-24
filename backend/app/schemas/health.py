"""Pydantic response schemas for the system health & hardware audit endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field


class GpuInfo(BaseModel):
    detected: bool
    name: str | None = None
    vram_total_mb: int | None = None
    vram_free_mb: int | None = None
    driver_version: str | None = None
    cuda_available_via_torch: bool = False
    detection_source: str = Field(description="torch, nvidia-smi, or none")


class HardwareStatus(BaseModel):
    os: str
    python_version: str
    cpu_cores_logical: int
    ram_total_gb: float
    ram_available_gb: float
    disk_drive: str
    disk_total_gb: float
    disk_free_gb: float
    gpu: GpuInfo


class DependencyStatus(BaseModel):
    ffmpeg_installed: bool
    ffmpeg_version: str | None = None
    pytorch_installed: bool
    pytorch_version: str | None = None


class StorageStatus(BaseModel):
    uploads_ready: bool
    processed_ready: bool
    outputs_ready: bool
    models_ready: bool


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str
    checkpoint: str
    hardware: HardwareStatus
    dependencies: DependencyStatus
    storage: StorageStatus