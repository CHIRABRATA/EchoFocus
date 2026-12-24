import type { ReactNode } from "react";

interface StatusCardProps {
  title: string;
  value: string;
  subtitle: string;
  icon: ReactNode;
  accent?: "cyan" | "violet" | "emerald" | "amber";
}

const accentStyles: Record<NonNullable<StatusCardProps["accent"]>, string> = {
  cyan: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
  violet: "text-violet-400 bg-violet-500/10 border-violet-500/20",
  emerald: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  amber: "text-amber-400 bg-amber-500/10 border-amber-500/20",
};

export function StatusCard({
  title,
  value,
  subtitle,
  icon,
  accent = "cyan",
}: StatusCardProps) {
  return (
    <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 transition-colors hover:border-violet-500/40">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-xl font-semibold text-slate-100">{value}</p>
          <p className="mt-1 text-xs text-slate-400">{subtitle}</p>
        </div>
        <div className={`rounded-lg border p-2.5 ${accentStyles[accent]}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}
