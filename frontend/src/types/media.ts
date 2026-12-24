export type MediaStatus =
  | "queued"
  | "extracting_audio"
  | "extracting_frames"
  | "synchronizing"
  | "completed"
  | "failed";

export interface SourceVideoMetadata {
  container_format: string;
  duration_sec: number;
  width: number;
  height: number;
  fps: number;
  video_codec: string;
  audio_codec: string;
  audio_sample_rate: number;
  audio_channels: number;
  file_size_bytes: number;
}

export interface SyncReport {
  target_fps: number;
  target_sample_rate: number;
  samples_per_frame: number;
  extracted_video_frames: number;
  extracted_audio_samples: number;
  aligned_frame_count: number;
  aligned_audio_samples: number;
  video_duration_sec: number;
  audio_duration_sec: number;
  aligned_duration_sec: number;
  sync_drift_ms: number;
  is_synchronized: boolean;
}

export interface FramePreviewItem {
  frame_index: number;
  filename: string;
  timestamp_sec: number;
  url: string;
}

export interface MediaRecord {
  media_id: string;
  sha256: string;
  original_filename: string;
  extension: string;
  status: MediaStatus;
  status_message: string;
  deduplicated: boolean;
  created_at: string;
  updated_at: string;
  source_metadata: SourceVideoMetadata;
  sync_report: SyncReport | null;
  sample_frames: FramePreviewItem[];
  video_url: string;
  audio_url: string | null;
  error: string | null;
}

export interface MediaListResponse {
  items: MediaRecord[];
  total: number;
}
