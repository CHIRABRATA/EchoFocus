import { Activity, AudioWaveform, Upload } from "lucide-react";
import { useState } from "react";
import { Dashboard } from "./pages/Dashboard";
import { MediaWorkspace } from "./pages/MediaWorkspace";

type ActiveTab = "workspace" | "system";

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("workspace");

  return (
    <div className="min-h-screen bg-charcoal-950 text-slate-100">
      <nav className="sticky top-0 z-20 border-b border-charcoal-700/80 bg-charcoal-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-violet-500/40 bg-gradient-to-br from-violet-500/20 to-cyan-500/20 text-cyan-300">
              <AudioWaveform className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-semibold tracking-tight text-white">
                EchoFocus
              </span>
              <p className="text-[11px] text-slate-400">
                Don't just hear the room. Choose whose voice matters.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 rounded-lg border border-charcoal-700 bg-charcoal-950 p-1">
            <button
              type="button"
              onClick={() => setActiveTab("workspace")}
              className={`inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                activeTab === "workspace"
                  ? "bg-violet-500/20 text-cyan-200"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Upload className="h-3.5 w-3.5" />
              Media Workspace
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("system")}
              className={`inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                activeTab === "system"
                  ? "bg-violet-500/20 text-cyan-200"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              System Health
            </button>
          </div>
        </div>
      </nav>

      {activeTab === "workspace" ? (
        <main className="mx-auto max-w-6xl px-6 py-8">
          <MediaWorkspace />
        </main>
      ) : (
        <Dashboard />
      )}
    </div>
  );
}
