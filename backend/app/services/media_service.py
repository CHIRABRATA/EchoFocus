"""Service layer for video ingestion, deduplication, FFmpeg normalization, and cleanup."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings
from app.schemas.media import FramePreviewItem, MediaRecord, MediaStatus, SyncReport
from app.utils.ffmpeg_utils import (
    MediaProcessingError,
    MediaValidationError,
    extract_mono_wav,
    extract_synced_frames,
    probe_video_file,
)

ALLOWED_EXTENSIONS = {".mp4", ".mov"}
_SAFE_ID_RE = re.compile(r"^[a-fA-F0-9]{8,64}$")
_SAFE_FRAME_RE = re.compile(r"^frame_\d{6}\.jpg$")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _trim_wav_samples(wav_path: Path, target_samples: int) -> None:
    """Trim a 16-bit PCM WAV file in place to an exact sample count."""
    with wave.open(str(wav_path), "rb") as src:
        params = src.getparams()
        raw_frames = src.readframes(target_samples)

    temp_path = wav_path.with_suffix(".tmp.wav")
    with wave.open(str(temp_path), "wb") as dst:
        dst.setparams(params)
        dst.writeframes(raw_frames)

    temp_path.replace(wav_path)


class MediaService:
    """Manages local media uploads, metadata persistence, and FFmpeg AV extraction."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.uploads_dir = settings.resolved_uploads_dir
        self.tmp_dir = self.uploads_dir / ".tmp"
        self.processed_dir = settings.resolved_processed_dir
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def _validate_media_id(self, media_id: str) -> str:
        if not _SAFE_ID_RE.match(media_id):
            raise MediaValidationError("Invalid media_id format.")
        return media_id

    def _record_path(self, media_id: str) -> Path:
        return self.processed_dir / media_id / "record.json"

    def _save_record(self, record: MediaRecord) -> None:
        path = self._record_path(record.media_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(record.model_dump_json(indent=2), encoding="utf-8")

    def _load_record(self, media_id: str) -> MediaRecord | None:
        path = self._record_path(media_id)
        if not path.is_file():
            return None
        return MediaRecord.model_validate_json(path.read_text(encoding="utf-8"))

    async def stage_and_validate_upload(self, file: UploadFile) -> tuple[MediaRecord, bool]:
        """Save upload to staging, validate format & audio stream, and deduplicate by SHA-256."""
        original_name = Path(file.filename or "upload.mp4").name
        ext = Path(original_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise MediaValidationError(
                f"Unsupported file format '{ext or 'none'}'. Only .mp4 and .mov are supported."
            )

        staged_path = self.tmp_dir / f"{uuid.uuid4().hex}{ext}"
        hasher = hashlib.sha256()

        try:
            with staged_path.open("wb") as out_fh:
                while chunk := await file.read(1024 * 1024):
                    hasher.update(chunk)
                    out_fh.write(chunk)

            sha256 = hasher.hexdigest()
            media_id = sha256[:16]

            metadata = probe_video_file(staged_path)

            if metadata.audio_codec == "none" or metadata.audio_channels <= 0:
                raise MediaValidationError(
                    "Video has no audio track. EchoFocus requires an audio stream."
                )

            existing = self._load_record(media_id)
            if existing is not None and existing.status == "completed":
                existing.deduplicated = True
                existing.updated_at = _utc_now_iso()
                existing.status_message = "Deduplicated via SHA-256; reusing local artifacts."
                self._save_record(existing)
                return existing, False

            final_video_path = self.uploads_dir / f"{media_id}{ext}"
            shutil.move(str(staged_path), str(final_video_path))

            now = _utc_now_iso()
            record = MediaRecord(
                media_id=media_id,
                sha256=sha256,
                original_filename=original_name,
                extension=ext,
                status="queued",
                status_message="Validated video and audio streams; queued for extraction.",
                deduplicated=False,
                created_at=now,
                updated_at=now,
                source_metadata=metadata,
                video_url=f"/api/v1/media/{media_id}/video",
            )
            self._save_record(record)
            return record, True
        finally:
            if staged_path.exists():
                staged_path.unlink(missing_ok=True)

    def _update_status(
        self, record: MediaRecord, status: MediaStatus, message: str
    ) -> MediaRecord:
        record.status = status
        record.status_message = message
        record.updated_at = _utc_now_iso()
        self._save_record(record)
        return record

    def _synchronize_streams(
        self,
        frames: list[Path],
        wav_path: Path,
        extracted_samples: int,
        target_fps: int = 25,
        target_sample_rate: int = 16000,
    ) -> SyncReport:
        samples_per_frame = target_sample_rate // target_fps
        extracted_frames = len(frames)

        video_duration_sec = round(extracted_frames / target_fps, 4)
        audio_duration_sec = round(extracted_samples / target_sample_rate, 4)

        max_audio_frames = extracted_samples // samples_per_frame
        aligned_frame_count = min(extracted_frames, max_audio_frames)
        aligned_audio_samples = aligned_frame_count * samples_per_frame

        if extracted_frames > aligned_frame_count:
            for extra_frame in frames[aligned_frame_count:]:
                extra_frame.unlink(missing_ok=True)

        if extracted_samples > aligned_audio_samples:
            _trim_wav_samples(wav_path, aligned_audio_samples)

        aligned_duration_sec = round(aligned_frame_count / target_fps, 4)
        final_audio_duration_sec = aligned_audio_samples / target_sample_rate
        sync_drift_ms = round(abs(aligned_duration_sec - final_audio_duration_sec) * 1000.0, 3)

        return SyncReport(
            target_fps=target_fps,
            target_sample_rate=target_sample_rate,
            samples_per_frame=samples_per_frame,
            extracted_video_frames=extracted_frames,
            extracted_audio_samples=extracted_samples,
            aligned_frame_count=aligned_frame_count,
            aligned_audio_samples=aligned_audio_samples,
            video_duration_sec=video_duration_sec,
            audio_duration_sec=audio_duration_sec,
            aligned_duration_sec=aligned_duration_sec,
            sync_drift_ms=sync_drift_ms,
            is_synchronized=aligned_frame_count > 0 and sync_drift_ms <= 1.0,
        )

    def process_media(self, media_id: str) -> None:
        """Run 16 kHz WAV extraction, 25 FPS frame extraction, and AV synchronization."""
        record = self._load_record(media_id)
        if record is None:
            return

        video_path = self.uploads_dir / f"{media_id}{record.extension}"
        media_dir = self.processed_dir / media_id
        wav_path = media_dir / "audio_16k.wav"
        frames_dir = media_dir / "frames"

        try:
            self._update_status(
                record, "extracting_audio", "Extracting 16 kHz mono PCM16 audio..."
            )
            wav_info = extract_mono_wav(video_path, wav_path, sample_rate=16000)

            self._update_status(
                record, "extracting_frames", "Extracting constant 25 FPS video frames..."
            )
            frames = extract_synced_frames(video_path, frames_dir, target_fps=25)

            self._update_status(
                record, "synchronizing", "Synchronizing 25 FPS frames with 16 kHz audio..."
            )
            sync_report = self._synchronize_streams(
                frames,
                wav_path,
                extracted_samples=wav_info["num_samples"],
                target_fps=25,
                target_sample_rate=16000,
            )

            aligned_frames = sorted(frames_dir.glob("frame_*.jpg"))
            sample_frames = self._build_sample_frames(media_id, aligned_frames, target_fps=25)

            record.sync_report = sync_report
            record.sample_frames = sample_frames
            record.audio_url = f"/api/v1/media/{media_id}/audio"
            self._update_status(
                record, "completed", "Audio-visual extraction and synchronization complete."
            )
        except (MediaProcessingError, Exception) as exc:  # noqa: BLE001
            record.error = str(exc)
            self._update_status(record, "failed", f"Processing failed: {exc}")

    def _build_sample_frames(
        self, media_id: str, frames: list[Path], target_fps: int = 25, max_samples: int = 8
    ) -> list[FramePreviewItem]:
        if not frames:
            return []
        step = max(1, len(frames) // max_samples)
        sampled = frames[::step][:max_samples]
        previews: list[FramePreviewItem] = []
        for frame_path in sampled:
            idx_str = frame_path.stem.split("_")[-1]
            idx = int(idx_str)
            previews.append(
                FramePreviewItem(
                    frame_index=idx,
                    filename=frame_path.name,
                    timestamp_sec=round(idx / target_fps, 2),
                    url=f"/api/v1/media/{media_id}/frames/{frame_path.name}",
                )
            )
        return previews

    def list_records(self) -> list[MediaRecord]:
        """Return all stored media records sorted newest-first."""
        records: list[MediaRecord] = []
        for record_file in self.processed_dir.glob("*/record.json"):
            try:
                records.append(
                    MediaRecord.model_validate_json(record_file.read_text(encoding="utf-8"))
                )
            except (OSError, json.JSONDecodeError, ValueError):
                continue
        records.sort(key=lambda r: r.created_at, reverse=True)
        return records

    def get_record(self, media_id: str) -> MediaRecord | None:
        self._validate_media_id(media_id)
        return self._load_record(media_id)

    def get_video_file(self, media_id: str) -> Path | None:
        record = self.get_record(media_id)
        if record is None:
            return None
        path = self.uploads_dir / f"{media_id}{record.extension}"
        return path if path.is_file() else None

    def get_audio_file(self, media_id: str) -> Path | None:
        self._validate_media_id(media_id)
        path = self.processed_dir / media_id / "audio_16k.wav"
        return path if path.is_file() else None

    def get_frame_file(self, media_id: str, frame_name: str) -> Path | None:
        self._validate_media_id(media_id)
        if not _SAFE_FRAME_RE.match(frame_name):
            raise MediaValidationError("Invalid frame filename.")
        path = self.processed_dir / media_id / "frames" / frame_name
        return path if path.is_file() else None

    def delete_media(self, media_id: str) -> bool:
        record = self.get_record(media_id)
        if record is None:
            return False
        video_path = self.uploads_dir / f"{media_id}{record.extension}"
        if video_path.exists():
            video_path.unlink(missing_ok=True)
        media_dir = self.processed_dir / media_id
        if media_dir.exists():
            shutil.rmtree(media_dir, ignore_errors=True)
        return True
