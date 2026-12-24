interface Stage {
  id: string;
  label: string;
  status: "done" | "active" | "upcoming";
}

const STAGES: Stage[] = [
  { id: "CP 0", label: "Hardware Audit & Model Research", status: "done" },
  { id: "CP 1", label: "Project Foundation & Health API", status: "active" },
  { id: "CP 2", label: "Video Upload & 16kHz/25FPS Sync", status: "upcoming" },
  { id: "CP 3", label: "Multi-Face & Lip Tracking", status: "upcoming" },
  { id: "CP 4", label: "AV Speaker Association (TalkNet)", status: "upcoming" },
  { id: "CP 5", label: "AI Voice Separation (Falcon)", status: "upcoming" },
];

export function CheckpointTracker() {
  return (
    <section className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-6">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
          Pipeline Build Roadmap
        </h2>
        <span className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2.5 py-0.5 text-xs font-medium text-violet-300">
          Offline-First Architecture
        </span>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {STAGES.map((stage) => {
          const badge =
            stage.status === "done"
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
              : stage.status === "active"
                ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-300"
                : "border-charcoal-700 bg-charcoal-800/60 text-slate-400";

          return (
            <div
              key={stage.id}
              className="flex items-center justify-between rounded-lg border border-charcoal-700/80 bg-charcoal-950/60 px-4 py-3"
            >
              <div>
                <p className="text-xs font-mono text-slate-400">{stage.id}</p>
                <p className="text-sm font-medium text-slate-200">{stage.label}</p>
              </div>
              <span
                className={`rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${badge}`}
              >
                {stage.status}
              </span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
