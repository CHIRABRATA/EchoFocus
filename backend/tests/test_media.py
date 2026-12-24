"""Automated tests for Checkpoint 2: video upload, FFmpeg extraction, AV sync, and cleanup."""

from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def _generate_synthetic_video(
    output_path: Path,
    *,
    with_audio: bool = True,
    duration_sec: int = 1,
    fps: int = 30,
    audio_sr: int = 48000,
) -> Path:
    """Create a tiny real MP4 or MOV test clip using FFmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None, "FFmpeg must be installed on PATH to run media tests."

    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size=320x240:rate={fps}:duration={duration_sec}",
    ]
    if with_audio:
        cmd += [
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:sample_rate={audio_sr}:duration={duration_sec}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ac",
            "2",
            "-shortest",
            str(output_path),
        ]
    else:
        cmd += [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(output_path),
        ]

    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    assert res.returncode == 0, f"Failed to create synthetic fixture: {res.stderr}"
    return output_path


@pytest.fixture()
def isolated_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Run FastAPI against an isolated temporary DATA_DIR so real workspace data stays untouched."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOGS_DIR", str(tmp_path / "logs"))
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        yield client

    get_settings.cache_clear()


def test_mp4_upload_extraction_sync_and_deduplication(
    isolated_client: TestClient, tmp_path: Path
) -> None:
    clip_path = _generate_synthetic_video(
        tmp_path / "sample_30fps_48k.mp4", with_audio=True, duration_sec=1, fps=30, audio_sr=48000
    )

    # 1. First upload triggers full FFmpeg 16 kHz + 25 FPS pipeline
    with clip_path.open("rb") as fh:
        upload_resp = isolated_client.post(
            "/api/v1/media/upload",
            files={"file": ("sample_30fps_48k.mp4", fh, "video/mp4")},
        )

    assert upload_resp.status_code == 202
    initial = upload_resp.json()
    media_id = initial["media_id"]
    assert initial["deduplicated"] is False
    assert initial["source_metadata"]["audio_sample_rate"] == 48000

    # 2. Fetch completed status & verify audio-video sync contract
    status_resp = isolated_client.get(f"/api/v1/media/{media_id}")
    assert status_resp.status_code == 200
    record = status_resp.json()
    assert record["status"] == "completed"

    sync = record["sync_report"]
    assert sync["target_fps"] == 25
    assert sync["target_sample_rate"] == 16000
    assert sync["samples_per_frame"] == 640
    assert sync["aligned_frame_count"] >= 20
    assert sync["aligned_audio_samples"] == sync["aligned_frame_count"] * 640
    assert sync["is_synchronized"] is True
    assert len(record["sample_frames"]) > 0

    # 3. Verify extracted WAV file on disk is truly 16 kHz mono PCM16
    wav_path = tmp_path / "data" / "processed" / media_id / "audio_16k.wav"
    assert wav_path.is_file()
    with wave.open(str(wav_path), "rb") as wf:
        assert wf.getframerate() == 16000
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2

    # 4. Verify frame & audio streaming endpoints work
    audio_resp = isolated_client.get(record["audio_url"])
    assert audio_resp.status_code == 200
    frame_resp = isolated_client.get(record["sample_frames"][0]["url"])
    assert frame_resp.status_code == 200

    # 5. Re-uploading the exact same file must deduplicate instead of re-processing
    with clip_path.open("rb") as fh:
        dup_resp = isolated_client.post(
            "/api/v1/media/upload",
            files={"file": ("renamed_copy.mp4", fh, "video/mp4")},
        )
    assert dup_resp.status_code == 202
    dup_data = dup_resp.json()
    assert dup_data["media_id"] == media_id
    assert dup_data["deduplicated"] is True
    assert dup_data["status"] == "completed"

    # 6. Delete local artifacts cleanly
    del_resp = isolated_client.delete(f"/api/v1/media/{media_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert not wav_path.exists()


def test_mov_upload_supported(isolated_client: TestClient, tmp_path: Path) -> None:
    mov_path = _generate_synthetic_video(tmp_path / "sample.mov", with_audio=True, duration_sec=1)
    with mov_path.open("rb") as fh:
        resp = isolated_client.post(
            "/api/v1/media/upload",
            files={"file": ("sample.mov", fh, "video/quicktime")},
        )
    assert resp.status_code == 202
    media_id = resp.json()["media_id"]

    status_resp = isolated_client.get(f"/api/v1/media/{media_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "completed"


def test_video_without_audio_is_rejected_and_cleaned_up(
    isolated_client: TestClient, tmp_path: Path
) -> None:
    silent_mp4 = _generate_synthetic_video(tmp_path / "silent.mp4", with_audio=False, duration_sec=1)
    with silent_mp4.open("rb") as fh:
        resp = isolated_client.post(
            "/api/v1/media/upload",
            files={"file": ("silent.mp4", fh, "video/mp4")},
        )

    assert resp.status_code == 422
    assert "no audio track" in resp.json()["detail"].lower()

    # Temp staging folder must be empty after rejection
    tmp_dir = tmp_path / "data" / "uploads" / ".tmp"
    assert list(tmp_dir.iterdir()) == []


def test_invalid_extension_and_corrupt_mp4_rejected(
    isolated_client: TestClient, tmp_path: Path
) -> None:
    # Wrong extension
    bad_ext_resp = isolated_client.post(
        "/api/v1/media/upload",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext_resp.status_code == 422
    assert "unsupported file format" in bad_ext_resp.json()["detail"].lower()

    # Corrupt bytes disguised as .mp4
    corrupt_resp = isolated_client.post(
        "/api/v1/media/upload",
        files={"file": ("fake.mp4", b"not-a-real-mp4-binary-header", "video/mp4")},
    )
    assert corrupt_resp.status_code == 422

    tmp_dir = tmp_path / "data" / "uploads" / ".tmp"
    assert list(tmp_dir.iterdir()) == []
