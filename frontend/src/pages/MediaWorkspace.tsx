import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  CopyCheck,
  Film,
  Loader2,
  Music,
  Trash2,
  Volume2,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { MediaUploadZone } from "../components/MediaUploadZone";
import {
  deleteMediaById,
  fetchMediaById,
  fetchMediaList,
  resolveMediaUrl,
  uploadVideoFile,
} from "../services/api";
import type { MediaRecord, MediaStatus } from "../types/media";

const PIPELINE_STEPS: { key: MediaStatus; label: string }[] = [
  { key: "queued", label: "Validated" },
  { key: "extracting_audio", label: "16 kHz WAV" },
  { key: "extracting_frames", label: "25 FPS Frames" },
  { key: "synchronizing", label: "AV Sync" },
  { key: "completed", label: "Ready" },
];

function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function MediaWorkspace() {
  const [items, setItems] = useState<MediaRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const selected = items.find((item) => item.media_id === selectedId) ?? items[0] ?? null;

  const loadLibrary = useCallback(async () => {
    try {
      const res = await fetchMediaList();
      setItems(res.items);
      if (res.items.length > 0 && !selectedId) {
        setSelectedId(res.items[0].media_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load media library.");
    }
  }, [selectedId]);

  useEffect(() => {
    void loadLibrary();
  }, [loadLibrary]);

  // Poll active processing job until completed or failed
  useEffect(() => {
    if (!selected || selected.status === "completed" || selected.status === "failed") {
      return;
    }

    const timer = window.setInterval(async () => {
      try {
        const updated = await fetchMediaById(selected.media_id);
        setItems((prev) =>
          prev.map((item) => (item.media_id === updated.media_id ? updated : item))
        );
      } catch {
        // Ignore transient poll error
      }
    }, 800);

    return () => window.clearInterval(timer);
  }, [selected]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    setNotice(null);
    try {
      const record = await uploadVideoFile(file);
      setItems((prev) => {
        const withoutOld = prev.filter((item) => item.media_id !== record.media_id);
        return [record, ...withoutOld];
      });
      setSelectedId(record.media_id);
      if (record.deduplicated) {
        setNotice(
          `Duplicate detected (SHA-256 match). Loaded existing processed artifacts for "${record.original_filename}" without re-running FFmpeg.`
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Video upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (mediaId: string) => {
    setError(null);
    setNotice(null);
    try {
      await deleteMediaById(mediaId);
      setItems((prev) => prev.filter((item) => item.media_id !== mediaId));
      if (selectedId === mediaId) {
        setSelectedId(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete media.");
    }
  };

  const activeStepIndex = selected
    ? PIPELINE_STEPS.findIndex((s) => s.key === selected.status)
    : -1;

  return (
    <div className="space-y-6">
      <MediaUploadZone uploading={uploading} onFileSelected={(f) => void handleUpload(f)} />

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
          <div>
            <p className="font-semibold">Validation / Processing Error</p>
            <p className="mt-0.5 text-xs text-rose-300">{error}</p>
          </div>
        </div>
      )}

      {notice && (
        <div className="flex items-start gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-4 text-sm text-cyan-200">
          <CopyCheck className="mt-0.5 h-5 w-5 shrink-0 text-cyan-400" />
          <p className="text-xs">{notice}</p>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Sidebar: Local Media Library */}
        <aside className="space-y-3 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Local Media Library ({items.length})
            </h2>
          </div>

          {items.length === 0 ? (
            <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-6 text-center text-xs text-slate-400">
              No videos ingested yet. Upload an MP4 or MOV clip above to extract 16 kHz audio
              and 25 FPS frames.
            </div>
          ) : (
            <div className="space-y-2">
              {items.map((item) => {
                const isSelected = selected?.media_id === item.media_id;
                return (
                  <div
                    key={item.media_id}
                    onClick={() => setSelectedId(item.media_id)}
                    className={`cursor-pointer rounded-xl border p-3.5 transition ${
                      isSelected
                        ? "border-cyan-500/60 bg-charcoal-800"
                        : "border-charcoal-700 bg-charcoal-900 hover:border-violet-500/40"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-100">
                          {item.original_filename}
                        </p>
                        <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                          ID: {item.media_id} • {item.source_metadata.duration_sec}s •{" "}
                          {formatBytes(item.source_metadata.file_size_bytes)}
                        </p>
                      </div>
                      <button
                        type="button"
                        title="Delete local artifacts"
                        onClick={(e) => {
                          e.stopPropagation();
                          void handleDelete(item.media_id);
                        }}
                        className="rounded-md p-1.5 text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-300"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>

                    <div className="mt-2.5 flex items-center justify-between text-[11px]">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-medium ${
                          item.status === "completed"
                            ? "bg-emerald-500/15 text-emerald-300"
                            : item.status === "failed"
                              ? "bg-rose-500/15 text-rose-300"
                              : "bg-cyan-500/15 text-cyan-300"
                        }`}
                      >
                        {item.status === "completed" ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : item.status === "failed" ? (
                          <AlertTriangle className="h-3 w-3" />
                        ) : (
                          <Loader2 className="h-3 w-3 animate-spin" />
                        )}
                        {item.status.replace("_", " ")}
                      </span>

                      {item.deduplicated && (
                        <span className="font-mono text-cyan-300">cached</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </aside>

        {/* Right Detail Panel: Status, Players, Metadata & Sync Filmstrip */}
        <section className="space-y-5 lg:col-span-8">
          {!selected ? (
            <div className="flex h-64 items-center justify-center rounded-xl border border-charcoal-700 bg-charcoal-900 text-sm text-slate-400">
              Select or upload a video to inspect extracted audio and synchronized frames.
            </div>
          ) : (
            <>
              {/* Processing Status Bar */}
              <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-base font-semibold text-white">
                      {selected.original_filename}
                    </h3>
                    <p className="text-xs text-slate-400">{selected.status_message}</p>
                  </div>
                  <span className="font-mono text-xs text-slate-400">
                    SHA-256: {selected.media_id}...
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-5 gap-2">
                  {PIPELINE_STEPS.map((step, idx) => {
                    const reached =
                      selected.status !== "failed" && activeStepIndex >= idx;
                    return (
                      <div
                        key={step.key}
                        className={`rounded-lg border px-2.5 py-2 text-center text-[11px] font-medium ${
                          reached
                            ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                            : "border-charcoal-700 bg-charcoal-950 text-slate-500"
                        }`}
                      >
                        {step.label}
                      </div>
                    );
                  })}
                </div>

                {selected.error && (
                  <p className="mt-3 rounded-lg bg-rose-500/10 p-3 text-xs text-rose-300">
                    {selected.error}
                  </p>
                )}
              </div>

              {/* Video & Extracted 16 kHz Audio Players */}
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
                  <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                    <Film className="h-4 w-4 text-violet-400" />
                    Source Video Preview
                  </div>
                  <video
                    key={selected.media_id}
                    controls
                    className="aspect-video w-full rounded-lg bg-black"
                    src={resolveMediaUrl(selected.video_url)}
                  />
                </div>

                <div className="flex flex-col justify-between rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
                  <div>
                    <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
                      <Volume2 className="h-4 w-4 text-cyan-400" />
                      Extracted 16 kHz Mono Audio
                    </div>
                    <p className="text-xs text-slate-400">
                      Normalized PCM16 mono waveform ready for TalkNet-ASD and Falcon target
                      speaker extraction.
                    </p>
                  </div>

                  {selected.audio_url ? (
                    <audio
                      key={selected.audio_url}
                      controls
                      className="mt-4 w-full"
                      src={resolveMediaUrl(selected.audio_url)}
                    />
                  ) : (
                    <div className="mt-4 flex items-center gap-2 rounded-lg border border-charcoal-700 bg-charcoal-950 p-3 text-xs text-slate-400">
                      <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
                      Extracting 16 kHz WAV...
                    </div>
                  )}

                  {selected.sync_report && (
                    <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                      <div className="rounded-lg bg-charcoal-950 p-2.5">
                        <p className="text-[11px] text-slate-400">Aligned Frames</p>
                        <p className="font-mono font-semibold text-cyan-300">
                          {selected.sync_report.aligned_frame_count} @{" "}
                          {selected.sync_report.target_fps} FPS
                        </p>
                      </div>
                      <div className="rounded-lg bg-charcoal-950 p-2.5">
                        <p className="text-[11px] text-slate-400">Sync Drift</p>
                        <p className="font-mono font-semibold text-emerald-300">
                          {selected.sync_report.sync_drift_ms} ms (
                          {selected.sync_report.samples_per_frame} smp/f)
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Metadata & Sync Telemetry Table */}
              <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5">
                <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-200">
                  <Music className="h-4 w-4 text-violet-400" />
                  Metadata & Synchronization Report
                </div>
                <div className="grid gap-3 text-xs sm:grid-cols-2 md:grid-cols-3">
                  <div className="rounded-lg bg-charcoal-950 p-3">
                    <p className="text-slate-400">Resolution & Source FPS</p>
                    <p className="mt-1 font-mono text-slate-100">
                      {selected.source_metadata.width}×{selected.source_metadata.height} @{" "}
                      {selected.source_metadata.fps} FPS
                    </p>
                  </div>
                  <div className="rounded-lg bg-charcoal-950 p-3">
                    <p className="text-slate-400">Source Audio</p>
                    <p className="mt-1 font-mono text-slate-100">
                      {selected.source_metadata.audio_codec} •{" "}
                      {selected.source_metadata.audio_sample_rate} Hz ({selected.source_metadata.audio_channels}ch)
                    </p>
                  </div>
                  <div className="rounded-lg bg-charcoal-950 p-3">
                    <p className="text-slate-400">Video Codec / Container</p>
                    <p className="mt-1 font-mono text-slate-100">
                      {selected.source_metadata.video_codec} ({selected.extension})
                    </p>
                  </div>
                  {selected.sync_report && (
                    <>
                      <div className="rounded-lg bg-charcoal-950 p-3">
                        <p className="text-slate-400">Aligned Audio Samples</p>
                        <p className="mt-1 font-mono text-cyan-300">
                          {selected.sync_report.aligned_audio_samples.toLocaleString()} @ 16 kHz
                        </p>
                      </div>
                      <div className="rounded-lg bg-charcoal-950 p-3">
                        <p className="text-slate-400">Aligned Duration</p>
                        <p className="mt-1 font-mono text-slate-100">
                          {selected.sync_report.aligned_duration_sec}s (vid{" "}
                          {selected.sync_report.video_duration_sec}s / aud{" "}
                          {selected.sync_report.audio_duration_sec}s)
                        </p>
                      </div>
                      <div className="rounded-lg bg-charcoal-950 p-3">
                        <p className="text-slate-400">Sync Lock Status</p>
                        <p className="mt-1 font-mono text-emerald-300">
                          {selected.sync_report.is_synchronized ? "LOCKED (<=120ms)" : "CHECK DRIFT"}
                        </p>
                      </div>
                    </>
                  )}
                </div>
              </div>

              {/* Extracted 25 FPS Frame Filmstrip */}
              {selected.sample_frames.length > 0 && (
                <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5">
                  <div className="mb-3 flex items-center justify-between">
                    <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-200">
                      <Clock className="h-4 w-4 text-cyan-400" />
                      Extracted 25 FPS Frame Filmstrip
                    </div>
                    <span className="font-mono text-[11px] text-slate-400">
                      Showing {selected.sample_frames.length} sampled frames
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {selected.sample_frames.map((frame) => (
                      <div
                        key={frame.frame_index}
                        className="overflow-hidden rounded-lg border border-charcoal-700 bg-charcoal-950"
                      >
                        <img
                          src={resolveMediaUrl(frame.url)}
                          alt={`Frame ${frame.frame_index}`}
                          className="aspect-video w-full object-cover"
                        />
                        <div className="flex items-center justify-between px-2 py-1 font-mono text-[10px] text-slate-400">
                          <span>#{frame.frame_index}</span>
                          <span className="text-cyan-300">{frame.timestamp_sec}s</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
