import type { ComputedInventoryStatus } from "../lib/api";

interface StatusConfig {
  label: string;
  classes: string;
}

const STATUS_MAP: Record<ComputedInventoryStatus, StatusConfig> = {
  FRESH: {
    label: "Fresh",
    classes: "border-emerald-200 bg-emerald-50 text-emerald-800",
  },
  NEAR_EXPIRY: {
    label: "Near Expiry",
    classes: "border-amber-200 bg-amber-50 text-amber-800",
  },
  CRITICAL: {
    label: "Critical",
    classes: "border-rose-300 bg-orange-50 text-rose-800",
  },
  EXPIRED: {
    label: "Expired",
    classes: "border-stone-300 bg-stone-100 text-rose-900/75",
  },
  SOLD_OUT: {
    label: "Sold Out",
    classes: "border-slate-200 bg-slate-100 text-slate-600",
  },
};

export function StatusBadge({ status }: { status: ComputedInventoryStatus }) {
  const config = STATUS_MAP[status];
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${config.classes}`}
    >
      {config.label}
    </span>
  );
}

export function SellabilityBadge({
  isSellable,
  label,
}: {
  isSellable: boolean;
  label: string;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${
        isSellable
          ? "border-emerald-200 bg-emerald-50 text-emerald-700"
          : "border-slate-200 bg-slate-100 text-slate-600"
      }`}
    >
      {label}
    </span>
  );
}

export function formatDaysRemaining(daysToExpiry: number): string {
  if (daysToExpiry < 0) {
    const overdue = Math.abs(daysToExpiry);
    return `Expired ${overdue} ${overdue === 1 ? "day" : "days"} ago`;
  }
  if (daysToExpiry === 0) {
    return "Expires today";
  }
  if (daysToExpiry === 1) {
    return "1 day left";
  }
  return `${daysToExpiry} days left`;
}
