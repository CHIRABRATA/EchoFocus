"""FFprobe and FFmpeg subprocess wrappers for safe local media processing."""

from __future__ import annotations

import json
import shutil
import subprocess
import wave
from fractions import Fraction
from pathlib import Path

from app.schemas.media import SourceVideoMetadata


class MediaValidationError(ValueError):
    """Raised when an uploaded file is invalid, corrupt, or missing required streams."""


class MediaProcessingError(RuntimeError):
    """Raised when FFmpeg fails during audio or frame extraction."""


def _require_binary(name: str) -> str:
    binary = shutil.which(name)
    if not binary:
        raise MediaProcessingError(f"Required media binary '{name}' was not found on PATH.")
    return binary


def _parse_fps(rate_str: str | None) -> float:
    if not rate_str or rate_str in {"0/0", "N/A"}:
        return 0.0
    try:
        val = float(Fraction(rate_str))
        return round(val, 3) if val > 0 else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def probe_video_file(file_path: Path) -> SourceVideoMetadata:
    """Inspect a video file using ffprobe and enforce both video and audio stream presence."""
    ffprobe_bin = _require_binary("ffprobe")
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise MediaValidationError(
            "File is not a valid readable video container. Please upload a valid MP4 or MOV file."
        )

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaValidationError("Unable to parse media metadata from uploaded file.") from exc

    streams = payload.get("streams", [])
    fmt = payload.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if video_stream is None:
        raise MediaValidationError("Uploaded file contains no video stream.")

    if audio_stream is None:
        raise MediaValidationError(
            "Uploaded video has no audio track. EchoFocus requires an audio stream for speech separation."
        )

    width = int(video_stream.get("width") or 0)
    height = int(video_stream.get("height") or 0)
    if width <= 0 or height <= 0:
        raise MediaValidationError("Uploaded video stream has invalid dimensions.")

    raw_duration = (
        fmt.get("duration")
        or video_stream.get("duration")
        or audio_stream.get("duration")
        or 0
    )
    try:
        duration_sec = round(float(raw_duration), 3)
    except (TypeError, ValueError):
        duration_sec = 0.0

    if duration_sec <= 0:
        raise MediaValidationError("Uploaded video has zero or unreadable duration.")

    fps = _parse_fps(video_stream.get("avg_frame_rate")) or _parse_fps(
        video_stream.get("r_frame_rate")
    )
    if fps <= 0:
        raise MediaValidationError("Unable to determine a valid video frame rate.")

    return SourceVideoMetadata(
        container_format=str(fmt.get("format_name", "unknown")),
        duration_sec=duration_sec,
        width=width,
        height=height,
        fps=fps,
        video_codec=str(video_stream.get("codec_name", "unknown")),
        audio_codec=str(audio_stream.get("codec_name", "unknown")),
        audio_sample_rate=int(audio_stream.get("sample_rate") or 0),
        audio_channels=int(audio_stream.get("channels") or 0),
        file_size_bytes=file_path.stat().st_size,
    )


def extract_mono_wav(input_video: Path, output_wav: Path, sample_rate: int = 16000) -> dict[str, int]:
    """Extract normalized mono 16-bit PCM WAV audio at the model's required sample rate."""
    ffmpeg_bin = _require_binary("ffmpeg")
    output_wav.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(input_video),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-acodec",
        "pcm_s16le",
        str(output_wav),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not output_wav.exists():
        raise MediaProcessingError(f"FFmpeg audio extraction failed: {result.stderr.strip()[-300:]}")

    with wave.open(str(output_wav), "rb") as wf:
        return {
            "sample_rate": wf.getframerate(),
            "channels": wf.getnchannels(),
            "sample_width_bytes": wf.getsampwidth(),
            "num_samples": wf.getnframes(),
        }


def extract_synced_frames(
    input_video: Path,
    frames_dir: Path,
    target_fps: int = 25,
    jpeg_quality: int = 3,
) -> list[Path]:
    """Extract constant-frame-rate video frames synchronized to target_fps."""
    ffmpeg_bin = _require_binary("ffmpeg")
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    output_pattern = frames_dir / "frame_%06d.jpg"
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(input_video),
        "-vf",
        f"fps={target_fps}",
        "-q:v",
        str(jpeg_quality),
        "-start_number",
        "0",
        str(output_pattern),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise MediaProcessingError(f"FFmpeg frame extraction failed: {result.stderr.strip()[-300:]}")

    frames = sorted(frames_dir.glob("frame_*.jpg"))
    if not frames:
        raise MediaProcessingError("FFmpeg produced zero video frames from the uploaded clip.")
    return frames