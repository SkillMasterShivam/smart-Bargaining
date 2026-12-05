import { Activity, AlertCircle, RefreshCw } from "lucide-react";
import type { HealthStatusResponse } from "../lib/api";

export type HealthState =
  | { kind: "loading" }
  | { kind: "healthy"; data: HealthStatusResponse }
  | { kind: "error"; message: string };

interface HealthBadgeProps {
  health: HealthState;
  onRefresh: () => void;
}

export function HealthBadge({ health, onRefresh }: HealthBadgeProps) {
  if (health.kind === "loading") {
    return (
      <div
        role="status"
        className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600 shadow-sm"
      >
        <RefreshCw className="h-3.5 w-3.5 animate-spin text-slate-500" />
        <span>Checking backend…</span>
      </div>
    );
  }

  if (health.kind === "error") {
    return (
      <div
        role="status"
        className="inline-flex items-center gap-2 rounded-full border border-rose-200 bg-rose-50 px-3.5 py-1.5 text-xs font-medium text-rose-800 shadow-sm"
      >
        <AlertCircle className="h-3.5 w-3.5 text-rose-600" />
        <span>Backend Unreachable</span>
        <button
          type="button"
          onClick={onRefresh}
          className="ml-1 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-900 transition hover:bg-rose-200"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div
      role="status"
      className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3.5 py-1.5 text-xs font-medium text-emerald-900 shadow-sm"
    >
      <span className="relative flex h-2 w-2">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
        <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-600" />
      </span>
      <Activity className="h-3.5 w-3.5 text-emerald-700" />
      <span>
        Backend Healthy · SQLite {health.data.database} (v{health.data.version})
      </span>
      <button
        type="button"
        onClick={onRefresh}
        aria-label="Refresh backend health"
        className="ml-1 rounded-full p-0.5 text-emerald-700 transition hover:bg-emerald-100"
      >
        <RefreshCw className="h-3 w-3" />
      </button>
    </div>
  );
}
