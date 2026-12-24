"""FFmpeg and FFprobe utilities for media probing, 16 kHz audio, and 25 FPS frame sync."""

from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path

from app.schemas.media import SourceVideoMetadata, SyncReport


class FFmpegError(RuntimeError):
    """Raised when an FFmpeg or FFprobe subprocess fails or is unavailable."""


def _require_binary(name: str) -> str:
    """Resolve an executable on PATH or raise FFmpegError."""
    resolved = shutil.which(name)
    if not resolved:
        raise FFmpegError(f"Required binary '{name}' was not found on PATH.")
    return resolved


def _run_subprocess(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run a media subprocess and raise FFmpegError on non-zero exit."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise FFmpegError(f"Failed to execute {cmd[0]}: {exc}") from exc

    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        raise FFmpegError(f"{cmd[0]} exited with code {result.returncode}: {stderr}")

    return result


def _parse_fps(rate_str: str | None) -> float:
    """Parse an FFprobe fractional frame rate string (e.g. '30000/1001') into float."""
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", maxsplit=1)
        num = float(num_s)
        den = float(den_s)
        return round(num / den, 4) if den != 0 else 0.0
    return round(float(rate_str), 4)


def probe_video(video_path: Path) -> SourceVideoMetadata:
    """Extract technical container, video, and audio metadata using ffprobe."""
    ffprobe = _require_binary("ffprobe")
    if not video_path.exists():
        raise FFmpegError(f"Video file does not exist: {video_path}")

    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    result = _run_subprocess(cmd)

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise FFmpegError(f"Invalid JSON from ffprobe for {video_path.name}") from exc

    streams = payload.get("streams", [])
    fmt = payload.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise FFmpegError(f"No video stream found in {video_path.name}")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration_raw = fmt.get("duration") or video_stream.get("duration") or "0"
    fps = _parse_fps(video_stream.get("avg_frame_rate")) or _parse_fps(
        video_stream.get("r_frame_rate")
    )

    return SourceVideoMetadata(
        container_format=str(fmt.get("format_name", "unknown")),
        duration_sec=round(float(duration_raw), 4),
        width=int(video_stream.get("width", 0)),
        height=int(video_stream.get("height", 0)),
        fps=fps,
        video_codec=str(video_stream.get("codec_name", "unknown")),
        audio_codec=str(audio_stream.get("codec_name", "none")) if audio_stream else "none",
        audio_sample_rate=int(audio_stream.get("sample_rate", 0)) if audio_stream else 0,
        audio_channels=int(audio_stream.get("channels", 0)) if audio_stream else 0,
        file_size_bytes=video_path.stat().st_size,
    )


def get_wav_sample_count(wav_path: Path) -> int:
    """Return the total number of audio frames/samples in a WAV file."""
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes()


def extract_audio_16khz_mono(
    video_path: Path,
    output_wav_path: Path,
    target_sample_rate: int = 16000,
) -> int:
    """Extract a 16 kHz mono 16-bit PCM WAV track and return its sample count."""
    ffmpeg = _require_binary("ffmpeg")
    output_wav_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(target_sample_rate),
        "-ac",
        "1",
        str(output_wav_path),
    ]
    _run_subprocess(cmd)

    if not output_wav_path.exists():
        raise FFmpegError(f"Expected WAV output was not created: {output_wav_path}")

    return get_wav_sample_count(output_wav_path)


def extract_frames_25fps(
    video_path: Path,
    frames_dir: Path,
    target_fps: int = 25,
) -> list[Path]:
    """Extract JPEG video frames at a constant frame rate and return sorted paths."""
    ffmpeg = _require_binary("ffmpeg")
    frames_dir.mkdir(parents=True, exist_ok=True)

    for existing in frames_dir.glob("frame_*.jpg"):
        existing.unlink()

    output_pattern = frames_dir / "frame_%06d.jpg"
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={target_fps}",
        "-q:v",
        "2",
        "-start_number",
        "0",
        str(output_pattern),
    ]
    _run_subprocess(cmd)

    return sorted(frames_dir.glob("frame_*.jpg"))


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


def synchronize_av_streams(
    frames: list[Path],
    wav_path: Path,
    target_fps: int = 25,
    target_sample_rate: int = 16000,
) -> SyncReport:
    """Align extracted 25 FPS frames and 16 kHz audio to exact frame-sample boundaries."""
    samples_per_frame = target_sample_rate // target_fps
    extracted_frames = len(frames)
    extracted_samples = get_wav_sample_count(wav_path)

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
