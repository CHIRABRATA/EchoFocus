import {
  AudioWaveform,
  CheckCircle2,
  Cpu,
  HardDrive,
  MemoryStick,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { CheckpointTracker } from "../components/CheckpointTracker";
import { StatusCard } from "../components/StatusCard";
import { useSystemHealth } from "../hooks/useSystemHealth";

export function Dashboard() {
  const { data, loading, error, lastUpdated, refresh } = useSystemHealth();

  const gpuTitle = data?.hardware.gpu.detected
    ? data.hardware.gpu.name ?? "NVIDIA GPU"
    : "No GPU Detected";

  const gpuSubtitle =
    data?.hardware.gpu.vram_total_mb != null
      ? `${data.hardware.gpu.vram_free_mb ?? "?"} / ${data.hardware.gpu.vram_total_mb} MiB VRAM free (${data.hardware.gpu.detection_source})`
      : "Running in CPU fallback mode";

  return (
    <div className="min-h-screen bg-charcoal-950 text-slate-100">
      {/* Top Studio Header */}
      <header className="border-b border-charcoal-700/80 bg-charcoal-900/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-500/40 bg-gradient-to-br from-violet-500/20 to-cyan-500/20 text-cyan-300">
              <AudioWaveform className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight text-white">
                EchoFocus
              </h1>
              <p className="text-xs text-slate-400">
                Don't just hear the room. Choose whose voice matters.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
                data?.status === "ok"
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : error
                    ? "border-rose-500/30 bg-rose-500/10 text-rose-300"
                    : "border-charcoal-700 bg-charcoal-800 text-slate-300"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  data?.status === "ok"
                    ? "bg-emerald-400"
                    : error
                      ? "bg-rose-400"
                      : "bg-slate-400"
                }`}
              />
              {data?.status === "ok"
                ? `Engine Online (v${data.version})`
                : error
                  ? "Backend Offline"
                  : "Connecting..."}
            </span>

            <button
              type="button"
              onClick={() => void refresh()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-cyan-500/50 hover:text-cyan-200 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
            <p className="font-semibold">Unable to reach FastAPI backend</p>
            <p className="mt-1 text-xs text-rose-300">
              {error}. Make sure Uvicorn is running on{" "}
              <code className="rounded bg-charcoal-950 px-1.5 py-0.5 text-cyan-300">
                http://127.0.0.1:8000
              </code>
              .
            </p>
          </div>
        )}

        {/* Privacy & Local Execution Banner */}
        <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-violet-500/20 bg-gradient-to-r from-charcoal-900 via-charcoal-900 to-violet-950/30 p-5">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-6 w-6 text-cyan-400" />
            <div>
              <p className="text-sm font-medium text-slate-100">
                Local-First Audio-Visual Engine Initialized
              </p>
              <p className="text-xs text-slate-400">
                All audio and video stays strictly on your machine. No cloud APIs required.
              </p>
            </div>
          </div>
          {lastUpdated && (
            <p className="text-xs font-mono text-slate-400">
              Last check: {lastUpdated.toLocaleTimeString()}
            </p>
          )}
        </section>

        {/* Live Hardware Telemetry Grid */}
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatusCard
            title="GPU Accelerator"
            value={loading && !data ? "Inspecting..." : gpuTitle}
            subtitle={gpuSubtitle}
            icon={<Cpu className="h-5 w-5" />}
            accent={data?.hardware.gpu.detected ? "cyan" : "amber"}
          />
          <StatusCard
            title="System Memory"
            value={
              data
                ? `${data.hardware.ram_available_gb} / ${data.hardware.ram_total_gb} GB`
                : "--"
            }
            subtitle="Available / Total RAM"
            icon={<MemoryStick className="h-5 w-5" />}
            accent="violet"
          />
          <StatusCard
            title="Project Disk"
            value={
              data
                ? `${data.hardware.disk_free_gb} / ${data.hardware.disk_total_gb} GB`
                : "--"
            }
            subtitle={data ? `Drive ${data.hardware.disk_drive}` : "Workspace storage"}
            icon={<HardDrive className="h-5 w-5" />}
            accent="emerald"
          />
          <StatusCard
            title="Runtime"
            value={data ? `Python ${data.hardware.python_version}` : "--"}
            subtitle={
              data
                ? `${data.hardware.cpu_cores_logical} logical CPU cores`
                : "Inspecting CPU..."
            }
            icon={<Cpu className="h-5 w-5" />}
            accent="cyan"
          />
        </section>

        {/* Dependencies & Storage Readiness */}
        {data && (
          <section className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
                Core Dependencies
              </h2>
              <ul className="mt-4 space-y-3 text-sm">
                <li className="flex items-center justify-between">
                  <span className="text-slate-300">FFmpeg Media Engine</span>
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium">
                    {data.dependencies.ffmpeg_installed ? (
                      <>
                        <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                        <span className="text-emerald-300">Installed</span>
                      </>
                    ) : (
                      <>
                        <XCircle className="h-4 w-4 text-rose-400" />
                        <span className="text-rose-300">Missing</span>
                      </>
                    )}
                  </span>
                </li>
                <li className="flex items-center justify-between">
                  <span className="text-slate-300">PyTorch Engine</span>
                  <span className="text-xs font-mono text-slate-400">
                    {data.dependencies.pytorch_installed
                      ? `v${data.dependencies.pytorch_version}`
                      : "Deferred until ML checkpoints"}
                  </span>
                </li>
              </ul>
            </div>

            <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
                Local Workspace Directories
              </h2>
              <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
                {(
                  [
                    ["data/uploads", data.storage.uploads_ready],
                    ["data/processed", data.storage.processed_ready],
                    ["data/outputs", data.storage.outputs_ready],
                    ["models/", data.storage.models_ready],
                  ] as const
                ).map(([label, ready]) => (
                  <div
                    key={label}
                    className="flex items-center justify-between rounded-lg border border-charcoal-700/80 bg-charcoal-950/70 px-3 py-2"
                  >
                    <span className="font-mono text-slate-300">{label}</span>
                    {ready ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-400" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        <CheckpointTracker />
      </main>
    </div>
  );
}
