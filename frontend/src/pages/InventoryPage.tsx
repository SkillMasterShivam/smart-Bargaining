import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpDown,
  Boxes,
  Package,
  Plus,
  RefreshCw,
  Search,
  Trash2,
} from "lucide-react";
import { BatchDetailModal } from "../components/BatchDetailModal";
import { AddBatchModal, AddProductModal } from "../components/InventoryForms";
import { KpiCard } from "../components/KpiCard";
import {
  formatDaysRemaining,
  SellabilityBadge,
  StatusBadge,
} from "../components/StatusBadge";
import {
  fetchDashboardSummary,
  fetchInventoryBatches,
  fetchProducts,
  type ComputedInventoryStatus,
  type DashboardSummary,
  type InventoryBatch,
  type Product,
} from "../lib/api";

const FILTER_OPTIONS: Array<{ value: ComputedInventoryStatus | ""; label: string }> = [
  { value: "", label: "All" },
  { value: "FRESH", label: "Fresh" },
  { value: "NEAR_EXPIRY", label: "Near Expiry" },
  { value: "CRITICAL", label: "Critical" },
  { value: "EXPIRED", label: "Expired" },
  { value: "SOLD_OUT", label: "Sold Out" },
];

export function InventoryPage() {
  const [batches, setBatches] = useState<InventoryBatch[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);

  const [statusFilter, setStatusFilter] = useState<ComputedInventoryStatus | "">("");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<"expiry_date" | "quantity_available" | "product_name">(
    "expiry_date",
  );
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedBatch, setSelectedBatch] = useState<InventoryBatch | null>(null);
  const [showAddProduct, setShowAddProduct] = useState(false);
  const [showAddBatch, setShowAddBatch] = useState(false);

  const loadInventory = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const [batchData, productData, summaryData] = await Promise.all([
          fetchInventoryBatches(
            {
              status: statusFilter,
              search,
              sort_by: sortBy,
              sort_order: sortOrder,
            },
            signal,
          ),
          fetchProducts(signal),
          fetchDashboardSummary(signal),
        ]);
        setBatches(batchData);
        setProducts(productData);
        setSummary(summaryData);
      } catch (err) {
        if (signal?.aborted) {
          return;
        }
        setError(err instanceof Error ? err.message : "Failed to load inventory data.");
      } finally {
        if (!signal?.aborted) {
          setLoading(false);
        }
      }
    },
    [statusFilter, search, sortBy, sortOrder],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadInventory(controller.signal);
    return () => controller.abort();
  }, [loadInventory]);

  return (
    <div className="space-y-6">
      {/* Header & Actions */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-slate-900">
            Inventory Batches
          </h2>
          <p className="mt-0.5 text-sm text-slate-600">
            Track shelf life, sellability, and lot quantities across store products.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setShowAddProduct(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-sm transition hover:bg-slate-50"
          >
            <Plus className="h-4 w-4 text-emerald-600" />
            Add Product
          </button>
          <button
            type="button"
            onClick={() => setShowAddBatch(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-emerald-700"
          >
            <Plus className="h-4 w-4" />
            Add Inventory Batch
          </button>
        </div>
      </div>

      {/* Inventory Summary Cards */}
      <section aria-label="Inventory Summary">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            title="Active Batches"
            value={summary ? String(summary.total_active_batches) : null}
            statusLabel={summary ? `${summary.total_products} products` : "Loading…"}
            helperText="Sellable non-expired lots"
            icon={Boxes}
            tone="emerald"
          />
          <KpiCard
            title="Near-Expiry Units"
            value={summary ? String(summary.total_near_expiry_units) : null}
            statusLabel={
              summary ? `${summary.near_expiry_batches + summary.critical_batches} lots` : "Loading…"
            }
            helperText="Critical + Near Expiry sellable"
            icon={Package}
            tone="amber"
          />
          <KpiCard
            title="Critical Batches"
            value={summary ? String(summary.critical_batches) : null}
            statusLabel={summary ? `${summary.critical_units} units` : "Loading…"}
            helperText="0–1 days remaining"
            icon={AlertTriangle}
            tone="amber"
          />
          <KpiCard
            title="Expired Units"
            value={summary ? String(summary.expired_units) : null}
            statusLabel={summary ? `${summary.expired_batches} expired lots` : "Loading…"}
            helperText="Not sellable"
            icon={Trash2}
            tone="slate"
          />
        </div>
      </section>

      {/* Filter & Sort Controls */}
      <section className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          {/* Status Pills */}
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by expiry status">
            {FILTER_OPTIONS.map((option) => {
              const active = statusFilter === option.value;
              return (
                <button
                  key={option.label}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setStatusFilter(option.value)}
                  className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? "bg-emerald-600 text-white shadow-sm"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {option.label}
                </button>
              );
            })}
          </div>

          {/* Search & Sort */}
          <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="search"
                aria-label="Search inventory by product name or batch code"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search product or batch code…"
                className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20 sm:w-64"
              />
            </div>

            <div className="flex items-center gap-2">
              <label htmlFor="inventory-sort-by" className="sr-only">
                Sort batches by
              </label>
              <select
                id="inventory-sort-by"
                value={sortBy}
                onChange={(e) =>
                  setSortBy(
                    e.target.value as "expiry_date" | "quantity_available" | "product_name",
                  )
                }
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              >
                <option value="expiry_date">Sort: Expiry Date</option>
                <option value="quantity_available">Sort: Qty Available</option>
                <option value="product_name">Sort: Product Name</option>
              </select>

              <button
                type="button"
                onClick={() => setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"))}
                aria-label={`Toggle sort direction (currently ${sortOrder})`}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <ArrowUpDown className="h-3.5 w-3.5" />
                <span>{sortOrder === "asc" ? "Asc" : "Desc"}</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Error State */}
      {error && (
        <div
          role="alert"
          className="flex flex-col items-start justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900 sm:flex-row sm:items-center"
        >
          <div className="flex items-center gap-2.5">
            <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadInventory()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-rose-100 px-3 py-1.5 text-xs font-semibold text-rose-900 hover:bg-rose-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div
          role="status"
          className="flex items-center justify-center gap-2.5 rounded-2xl border border-slate-200 bg-white p-12 text-sm text-slate-600 shadow-sm"
        >
          <RefreshCw className="h-4 w-4 animate-spin text-emerald-600" />
          <span>Loading inventory batches…</span>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && batches.length === 0 && (
        <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center shadow-sm">
          <Package className="mx-auto h-10 w-10 text-slate-400" />
          <h3 className="mt-3 text-base font-semibold text-slate-900">
            {statusFilter || search
              ? "No inventory batches match your filters"
              : "No inventory batches in database yet"}
          </h3>
          <p className="mx-auto mt-1.5 max-w-lg text-xs leading-relaxed text-slate-600">
            {statusFilter || search
              ? "Try clearing your search term or selecting All statuses."
              : "Add a product and batch above, or run python -m app.seed_demo in backend/ to load synthetic demo records."}
          </p>
        </section>
      )}

      {/* Data Table (Desktop) & Card List (Mobile) */}
      {!loading && !error && batches.length > 0 && (
        <>
          <div className="hidden overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm md:block">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3.5">Product</th>
                    <th className="px-4 py-3.5">Batch Code</th>
                    <th className="px-4 py-3.5">Category</th>
                    <th className="px-4 py-3.5">Qty Available</th>
                    <th className="px-4 py-3.5">Expiry Date</th>
                    <th className="px-4 py-3.5">Days Remaining</th>
                    <th className="px-4 py-3.5">Status</th>
                    <th className="px-4 py-3.5">Sellable</th>
                    <th className="px-4 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {batches.map((batch) => (
                    <tr
                      key={batch.id}
                      className={`transition hover:bg-slate-50/80 ${
                        batch.computed_status === "EXPIRED" ? "bg-stone-50/60 text-slate-500" : ""
                      }`}
                    >
                      <td className="px-4 py-3.5 font-semibold text-slate-900">
                        {batch.product.name}
                      </td>
                      <td className="px-4 py-3.5 font-mono text-xs text-slate-600">
                        {batch.batch_code}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-600">
                        {batch.product.category}
                      </td>
                      <td className="px-4 py-3.5 text-xs font-medium text-slate-800">
                        {batch.quantity_available} / {batch.quantity_received} {batch.product.unit}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-700">{batch.expiry_date}</td>
                      <td className="px-4 py-3.5 text-xs font-medium text-slate-700">
                        {formatDaysRemaining(batch.days_to_expiry)}
                      </td>
                      <td className="px-4 py-3.5">
                        <StatusBadge status={batch.computed_status} />
                      </td>
                      <td className="px-4 py-3.5">
                        <SellabilityBadge
                          isSellable={batch.is_sellable}
                          label={batch.sellability_label}
                        />
                      </td>
                      <td className="px-4 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={() => setSelectedBatch(batch)}
                          className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Mobile Card Layout */}
          <div className="space-y-3 md:hidden">
            {batches.map((batch) => (
              <article
                key={batch.id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-mono text-xs font-semibold text-emerald-700">
                      {batch.batch_code}
                    </p>
                    <h3 className="text-sm font-bold text-slate-900">{batch.product.name}</h3>
                    <p className="text-xs text-slate-500">{batch.product.category}</p>
                  </div>
                  <StatusBadge status={batch.computed_status} />
                </div>

                <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-100 pt-3 text-xs">
                  <div>
                    <span className="text-slate-500">Available: </span>
                    <span className="font-semibold text-slate-900">
                      {batch.quantity_available} / {batch.quantity_received} {batch.product.unit}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500">Expires: </span>
                    <span className="font-semibold text-slate-900">{batch.expiry_date}</span>
                  </div>
                  <div>
                    <span className="font-medium text-slate-700">
                      {formatDaysRemaining(batch.days_to_expiry)}
                    </span>
                  </div>
                  <div>
                    <SellabilityBadge
                      isSellable={batch.is_sellable}
                      label={batch.sellability_label}
                    />
                  </div>
                </div>

                <div className="mt-3 flex justify-end">
                  <button
                    type="button"
                    onClick={() => setSelectedBatch(batch)}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    View &amp; Adjust Stock
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}

      {/* Modals */}
      {selectedBatch && (
        <BatchDetailModal
          batch={selectedBatch}
          onClose={() => setSelectedBatch(null)}
          onUpdated={(updated) => {
            setSelectedBatch(updated);
            void loadInventory();
          }}
        />
      )}

      {showAddProduct && (
        <AddProductModal
          onClose={() => setShowAddProduct(false)}
          onCreated={() => {
            setShowAddProduct(false);
            void loadInventory();
          }}
        />
      )}

      {showAddBatch && (
        <AddBatchModal
          products={products}
          defaultReferenceDate={summary?.reference_date}
          onClose={() => setShowAddBatch(false)}
          onCreated={() => {
            setShowAddBatch(false);
            void loadInventory();
          }}
        />
      )}
    </div>
  );
}
