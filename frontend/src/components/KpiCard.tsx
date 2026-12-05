import type { LucideIcon } from "lucide-react";

interface KpiCardProps {
  title: string;
  value: string | null;
  statusLabel: string;
  helperText: string;
  icon: LucideIcon;
  tone?: "emerald" | "amber" | "sky" | "slate";
}

const TONE_CLASSES: Record<NonNullable<KpiCardProps["tone"]>, string> = {
  emerald: "bg-emerald-50 text-emerald-700 border-emerald-200",
  amber: "bg-amber-50 text-amber-700 border-amber-200",
  sky: "bg-sky-50 text-sky-700 border-sky-200",
  slate: "bg-slate-100 text-slate-700 border-slate-200",
};

export function KpiCard({
  title,
  value,
  statusLabel,
  helperText,
  icon: Icon,
  tone = "emerald",
}: KpiCardProps) {
  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition hover:border-slate-300">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
            {value ?? "—"}
          </p>
        </div>
        <div className={`rounded-xl border p-2.5 ${TONE_CLASSES[tone]}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <span className="inline-flex items-center rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
          {statusLabel}
        </span>
        <span className="text-right text-xs text-slate-500">{helperText}</span>
      </div>
    </article>
  );
}
