"""Pydantic schemas for video ingestion, metadata, and audio-video synchronization."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

MediaStatus = Literal[
    "queued",
    "extracting_audio",
    "extracting_frames",
    "synchronizing",
    "completed",
    "failed",
]


class SourceVideoMetadata(BaseModel):
    container_format: str
    duration_sec: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: str
    audio_sample_rate: int
    audio_channels: int
    file_size_bytes: int


class SyncReport(BaseModel):
    target_fps: int
    target_sample_rate: int
    samples_per_frame: int
    extracted_video_frames: int
    extracted_audio_samples: int
    aligned_frame_count: int
    aligned_audio_samples: int
    video_duration_sec: float
    audio_duration_sec: float
    aligned_duration_sec: float
    sync_drift_ms: float
    is_synchronized: bool


class FramePreviewItem(BaseModel):
    frame_index: int
    filename: str
    timestamp_sec: float
    url: str


class MediaRecord(BaseModel):
    media_id: str = Field(description="16-char prefix of the uploaded file's SHA-256 digest")
    sha256: str
    original_filename: str
    extension: str
    status: MediaStatus
    status_message: str
    deduplicated: bool = False
    created_at: str
    updated_at: str
    source_metadata: SourceVideoMetadata
    sync_report: SyncReport | None = None
    sample_frames: list[FramePreviewItem] = Field(default_factory=list)
    video_url: str
    audio_url: str | None = None
    error: str | None = None


class MediaListResponse(BaseModel):
    items: list[MediaRecord]
    total: int


class MediaDeleteResponse(BaseModel):
    media_id: str
    deleted: bool
    message: str