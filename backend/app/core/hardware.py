"""Local hardware and runtime dependency inspection utilities."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

import psutil

from app.schemas.health import DependencyStatus, GpuInfo, HardwareStatus


def _probe_nvidia_smi() -> dict[str, str | int] | None:
    """Query NVIDIA GPU specs without requiring PyTorch to be installed."""
    if not shutil.which("nvidia-smi"):
        return None
    try:
        output = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,driver_version",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=3,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not output:
            return None
        first_gpu = output.splitlines()[0]
        name, total_mb, free_mb, driver = [part.strip() for part in first_gpu.split(",")]
        return {
            "name": name,
            "vram_total_mb": int(float(total_mb)),
            "vram_free_mb": int(float(free_mb)),
            "driver_version": driver,
        }
    except (subprocess.SubprocessError, ValueError, OSError):
        return None


def _probe_ffmpeg() -> tuple[bool, str | None]:
    """Check whether FFmpeg is available on PATH and read its version banner."""
    if not shutil.which("ffmpeg"):
        return False, None
    try:
        output = subprocess.check_output(
            ["ffmpeg", "-version"],
            text=True,
            timeout=3,
            stderr=subprocess.DEVNULL,
        )
        first_line = output.splitlines()[0].strip() if output else None
        return True, first_line
    except (subprocess.SubprocessError, OSError):
        return False, None


def inspect_system(target_path: Path) -> tuple[HardwareStatus, DependencyStatus]:
    """Collect real-time hardware, GPU, and dependency telemetry."""
    ram = psutil.virtual_memory()
    disk_root = target_path if target_path.exists() else Path.cwd()
    disk = shutil.disk_usage(disk_root)

    # Check PyTorch gracefully (not required during Checkpoint 1 foundation)
    pytorch_installed = False
    pytorch_version: str | None = None
    torch_cuda_available = False
    gpu_info = GpuInfo(detected=False, detection_source="none")

    try:
        import torch  # type: ignore[import-not-found]

        pytorch_installed = True
        pytorch_version = torch.__version__
        torch_cuda_available = bool(torch.cuda.is_available())
        if torch_cuda_available:
            props = torch.cuda.get_device_properties(0)
            free_bytes, total_bytes = torch.cuda.mem_get_info(0)
            gpu_info = GpuInfo(
                detected=True,
                name=props.name,
                vram_total_mb=int(total_bytes // (1024 * 1024)),
                vram_free_mb=int(free_bytes // (1024 * 1024)),
                cuda_available_via_torch=True,
                detection_source="torch",
            )
    except ImportError:
        pass

    # Enrich or fall back to nvidia-smi so RTX GPU specs show up immediately
    smi = _probe_nvidia_smi()
    if smi is not None:
        if not gpu_info.detected:
            gpu_info = GpuInfo(
                detected=True,
                name=str(smi["name"]),
                vram_total_mb=int(smi["vram_total_mb"]),
                vram_free_mb=int(smi["vram_free_mb"]),
                driver_version=str(smi["driver_version"]),
                cuda_available_via_torch=torch_cuda_available,
                detection_source="nvidia-smi",
            )
        else:
            gpu_info.driver_version = str(smi["driver_version"])

    ffmpeg_ok, ffmpeg_ver = _probe_ffmpeg()

    hardware = HardwareStatus(
        os=platform.platform(),
        python_version=platform.python_version(),
        cpu_cores_logical=os.cpu_count() or 1,
        ram_total_gb=round(ram.total / 1e9, 2),
        ram_available_gb=round(ram.available / 1e9, 2),
        disk_drive=str(disk_root.anchor or disk_root),
        disk_total_gb=round(disk.total / 1e9, 2),
        disk_free_gb=round(disk.free / 1e9, 2),
        gpu=gpu_info,
    )

    dependencies = DependencyStatus(
        ffmpeg_installed=ffmpeg_ok,
        ffmpeg_version=ffmpeg_ver,
        pytorch_installed=pytorch_installed,
        pytorch_version=pytorch_version,
    )

    return hardware, dependencies
    