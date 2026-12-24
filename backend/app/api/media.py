"""REST API endpoints for video upload, metadata, synced artifacts, and cleanup."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.config import Settings, get_settings
from app.schemas.media import MediaDeleteResponse, MediaListResponse, MediaRecord
from app.services.media_service import MediaService
from app.utils.ffmpeg_utils import MediaProcessingError, MediaValidationError

router = APIRouter(prefix="/media", tags=["Media Ingestion"])


def get_media_service(settings: Settings = Depends(get_settings)) -> MediaService:
    return MediaService(settings)


@router.post("/upload", response_model=MediaRecord, status_code=status.HTTP_202_ACCEPTED)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    service: MediaService = Depends(get_media_service),
) -> MediaRecord:
    """Upload an MP4 or MOV video, validate streams, deduplicate, and start AV extraction."""
    try:
        record, should_process = await service.stage_and_validate_upload(file)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except MediaProcessingError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    if should_process:
        background_tasks.add_task(service.process_media, record.media_id)

    return record


@router.get("", response_model=MediaListResponse)
def list_media(service: MediaService = Depends(get_media_service)) -> MediaListResponse:
    """List all uploaded and processed local media items."""
    items = service.list_records()
    return MediaListResponse(items=items, total=len(items))


@router.get("/{media_id}", response_model=MediaRecord)
def get_media_status(
    media_id: str,
    service: MediaService = Depends(get_media_service),
) -> MediaRecord:
    """Fetch current processing status, metadata report, and sync telemetry."""
    try:
        record = service.get_record(media_id)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media item not found.")
    return record


@router.get("/{media_id}/video")
def stream_original_video(
    media_id: str,
    service: MediaService = Depends(get_media_service),
) -> FileResponse:
    """Serve the original uploaded video for local playback."""
    try:
        video_path = service.get_video_file(media_id)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if video_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video file not found.")

    media_type = "video/quicktime" if video_path.suffix.lower() == ".mov" else "video/mp4"
    return FileResponse(path=video_path, media_type=media_type, filename=video_path.name)


@router.get("/{media_id}/audio")
def stream_extracted_audio(
    media_id: str,
    service: MediaService = Depends(get_media_service),
) -> FileResponse:
    """Serve the extracted 16 kHz mono WAV file."""
    try:
        audio_path = service.get_audio_file(media_id)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if audio_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extracted audio not ready or not found.",
        )
    return FileResponse(path=audio_path, media_type="audio/wav", filename=f"{media_id}_16k.wav")


@router.get("/{media_id}/frames/{frame_name}")
def get_extracted_frame(
    media_id: str,
    frame_name: str,
    service: MediaService = Depends(get_media_service),
) -> FileResponse:
    """Serve an extracted 25 FPS video frame JPEG."""
    try:
        frame_path = service.get_frame_file(media_id, frame_name)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if frame_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Frame not found.")
    return FileResponse(path=frame_path, media_type="image/jpeg")


@router.delete("/{media_id}", response_model=MediaDeleteResponse)
def delete_media(
    media_id: str,
    service: MediaService = Depends(get_media_service),
) -> MediaDeleteResponse:
    """Remove the uploaded video and all extracted local files for a media item."""
    try:
        deleted = service.delete_media(media_id)
    except MediaValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media item not found.")

    return MediaDeleteResponse(
        media_id=media_id,
        deleted=True,
        message="Local upload and extracted audio/frame artifacts removed.",
    )