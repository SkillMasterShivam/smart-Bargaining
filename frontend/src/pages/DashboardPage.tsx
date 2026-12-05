import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  Clock,
  Handshake,
  Info,
  Leaf,
  Package,
  RefreshCw,
  ShieldCheck,
  Tag,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HealthState } from "../components/HealthBadge";
import { KpiCard } from "../components/KpiCard";
import { fetchDashboardSummary, type DashboardSummary } from "../lib/api";

interface DashboardPageProps {
  health: HealthState;
}

export function DashboardPage({ health }: DashboardPageProps) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchDashboardSummary(signal);
      setSummary(data);
    } catch (err) {
      if (signal?.aborted) {
        return;
      }
      setError(err instanceof Error ? err.message : "Failed to load dashboard summary.");
    } finally {
      if (!signal?.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadSummary(controller.signal);
    return () => controller.abort();
  }, [loadSummary]);

  const inventoryBreakdown = summary
    ? [
        { bucket: "Fresh", units: summary.fresh_units, color: "#059669" },
        { bucket: "Near Expiry", units: summary.near_expiry_only_units, color: "#d97706" },
        { bucket: "Critical", units: summary.critical_units, color: "#e11d48" },
        { bucket: "Expired", units: summary.expired_units, color: "#78716c" },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Synthetic Demo Notice */}
      <div
        role="note"
        className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-xs text-amber-950 shadow-sm sm:items-center"
      >
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 sm:mt-0" />
        <p className="font-medium">
          Demo mode: inventory records are synthetic. AI recommendations are not yet active.
        </p>
      </div>

      {/* Summary Error */}
      {error && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadSummary()}
            className="inline-flex items-center gap-1 rounded-lg bg-rose-100 px-2.5 py-1 font-semibold text-rose-900 hover:bg-rose-200"
          >
            <RefreshCw className="h-3 w-3" />
            Retry
          </button>
        </div>
      )}

      {/* KPI Grid */}
      <section aria-label="Key Performance Indicators">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            title="Near-Expiry Units"
            value={loading ? "…" : summary ? String(summary.total_near_expiry_units) : "—"}
            statusLabel={
              summary
                ? `${summary.critical_batches} critical · ${summary.near_expiry_batches} near-expiry lots`
                : "Database unavailable"
            }
            helperText={summary ? `${summary.total_active_batches} active batches` : "Awaiting API"}
            icon={Package}
            tone="amber"
          />
          <KpiCard
            title="Potential Waste Avoided"
            value={summary?.potential_waste_avoided ?? "Pending"}
            statusLabel="Not calculated yet"
            helperText={
              summary?.potential_waste_avoided_note ?? "Available after pricing analysis."
            }
            icon={Leaf}
            tone="emerald"
          />
          <KpiCard
            title="Recommended Markdowns"
            value={summary ? String(summary.recommended_markdowns) : "0"}
            statusLabel="Pricing engine pending."
            helperText="No markdowns computed"
            icon={Tag}
            tone="sky"
          />
          <KpiCard
            title="Active Negotiations"
            value={summary ? String(summary.active_negotiations) : "0"}
            statusLabel="Negotiation engine pending."
            helperText="No active sessions"
            icon={Handshake}
            tone="slate"
          />
        </div>
      </section>

      {/* Main Overview Cards */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Database-Derived Stock Status Breakdown */}
        <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Current Inventory Units by Expiry Tier
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Live breakdown derived from SQLite inventory batches (reference date:{" "}
                {summary?.reference_date ?? "—"}).
              </p>
            </div>
            <Link
              to="/inventory"
              className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-emerald-700 transition hover:bg-emerald-50"
            >
              Manage Inventory
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="mt-5">
            {summary && summary.total_batches > 0 ? (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={inventoryBreakdown} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="bucket" tick={{ fontSize: 12, fill: "#475569" }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#475569" }} />
                    <Tooltip />
                    <Bar dataKey="units" radius={[8, 8, 0, 0]}>
                      {inventoryBreakdown.map((entry) => (
                        <Cell key={entry.bucket} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 text-center">
                <BarChart3 className="h-8 w-8 text-slate-400" />
                <p className="mt-3 text-sm font-semibold text-slate-800">
                  {loading ? "Loading inventory summary…" : "No inventory batches in database yet"}
                </p>
                <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-500">
                  Add products and batches in the Inventory tab or run{" "}
                  <code className="rounded bg-slate-200/70 px-1 py-0.5">python -m app.seed_demo</code>{" "}
                  to populate synthetic demo inventory.
                </p>
              </div>
            )}
          </div>
        </section>

        {/* Backend & Inventory Snapshot */}
        <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-emerald-600" />
            <h2 className="text-base font-semibold text-slate-900">Store &amp; API Snapshot</h2>
          </div>

          <div className="mt-4 space-y-3 text-xs">
            <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
              <p className="font-semibold text-slate-700">Inventory Counters</p>
              <dl className="mt-2 space-y-1 text-slate-600">
                <div className="flex justify-between">
                  <dt>Catalog Products</dt>
                  <dd className="font-semibold text-slate-900">
                    {summary?.total_products ?? "—"}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt>Active Batches</dt>
                  <dd className="font-semibold text-emerald-700">
                    {summary?.total_active_batches ?? "—"}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt>Sold Out Batches</dt>
                  <dd className="font-semibold text-slate-900">
                    {summary?.sold_out_batches ?? "—"}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt>Expired Units (Not sellable)</dt>
                  <dd className="font-semibold text-rose-700">
                    {summary?.expired_units ?? "—"}
                  </dd>
                </div>
              </dl>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
              <p className="font-semibold text-slate-700">API &amp; SQLite Connection</p>
              {health.kind === "loading" && (
                <p className="mt-1 flex items-center gap-1.5 text-slate-500">
                  <Clock className="h-3.5 w-3.5" />
                  Querying /health endpoint…
                </p>
              )}
              {health.kind === "error" && (
                <p className="mt-1 text-rose-700">{health.message}</p>
              )}
              {health.kind === "healthy" && (
                <dl className="mt-2 space-y-1 text-slate-600">
                  <div className="flex justify-between">
                    <dt>Service</dt>
                    <dd className="font-medium text-slate-900">{health.data.app_name}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Database</dt>
                    <dd className="font-medium text-emerald-700">{health.data.database}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Version</dt>
                    <dd className="font-medium text-slate-900">{health.data.version}</dd>
                  </div>
                </dl>
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
