import { FileVideo, Loader2, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";

interface MediaUploadZoneProps {
  uploading: boolean;
  onFileSelected: (file: File) => void;
}

export function MediaUploadZone({ uploading, onFileSelected }: MediaUploadZoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0 || uploading) return;
    onFileSelected(files[0]);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handleFiles(e.dataTransfer.files);
      }}
      onClick={() => !uploading && inputRef.current?.click()}
      className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition ${
        dragging
          ? "border-cyan-400 bg-cyan-500/10"
          : "border-charcoal-700 bg-charcoal-900/80 hover:border-violet-500/50 hover:bg-charcoal-900"
      } ${uploading ? "pointer-events-none opacity-70" : ""}`}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".mp4,.mov,video/mp4,video/quicktime"
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl border border-violet-500/30 bg-violet-500/10 text-cyan-300">
        {uploading ? (
          <Loader2 className="h-6 w-6 animate-spin" />
        ) : (
          <UploadCloud className="h-6 w-6" />
        )}
      </div>

      <h3 className="mt-4 text-base font-semibold text-slate-100">
        {uploading ? "Uploading & Validating Streams..." : "Drop MP4 or MOV Video Here"}
      </h3>
      <p className="mt-1 text-xs text-slate-400">
        Or click to browse local files. EchoFocus validates audio presence, deduplicates by
        SHA-256, and normalizes to 16 kHz mono WAV + 25 FPS frames.
      </p>

      <div className="mt-4 inline-flex items-center gap-2 rounded-full border border-charcoal-700 bg-charcoal-950 px-3 py-1 text-[11px] font-mono text-slate-400">
        <FileVideo className="h-3.5 w-3.5 text-violet-400" />
        Supported: .mp4, .mov • 100% Local Processing
      </div>
    </div>
  );
}
