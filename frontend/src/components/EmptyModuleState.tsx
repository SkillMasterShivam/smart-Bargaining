import type { LucideIcon } from "lucide-react";

interface EmptyModuleStateProps {
  title: string;
  description: string;
  plannedPhase: string;
  icon: LucideIcon;
}

export function EmptyModuleState({
  title,
  description,
  plannedPhase,
  icon: Icon,
}: EmptyModuleStateProps) {
  return (
    <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center shadow-sm">
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
        <Icon className="h-6 w-6" />
      </div>
      <span className="mt-4 inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
        {plannedPhase}
      </span>
      <h2 className="mt-3 text-lg font-semibold text-slate-900">{title}</h2>
      <p className="mx-auto mt-2 max-w-xl text-sm leading-relaxed text-slate-600">{description}</p>
    </section>
  );
}
