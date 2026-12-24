export interface GpuInfo {
  detected: boolean;
  name: string | null;
  vram_total_mb: number | null;
  vram_free_mb: number | null;
  driver_version: string | null;
  cuda_available_via_torch: boolean;
  detection_source: string;
}

export interface HardwareStatus {
  os: string;
  python_version: string;
  cpu_cores_logical: number;
  ram_total_gb: number;
  ram_available_gb: number;
  disk_drive: string;
  disk_total_gb: number;
  disk_free_gb: number;
  gpu: GpuInfo;
}

export interface DependencyStatus {
  ffmpeg_installed: boolean;
  ffmpeg_version: string | null;
  pytorch_installed: boolean;
  pytorch_version: string | null;
}

export interface StorageStatus {
  uploads_ready: boolean;
  processed_ready: boolean;
  outputs_ready: boolean;
  models_ready: boolean;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  checkpoint: string;
  hardware: HardwareStatus;
  dependencies: DependencyStatus;
  storage: StorageStatus;
}

