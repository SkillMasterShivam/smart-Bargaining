import { useEffect, useState, type FormEvent } from "react";
import { AlertTriangle, X } from "lucide-react";
import { adjustBatchQuantity, type InventoryBatch } from "../lib/api";
import { formatDaysRemaining, SellabilityBadge, StatusBadge } from "./StatusBadge";

interface BatchDetailModalProps {
  batch: InventoryBatch;
  onClose: () => void;
  onUpdated: (updated: InventoryBatch) => void;
}

export function BatchDetailModal({ batch, onClose, onUpdated }: BatchDetailModalProps) {
  const [quantityInput, setQuantityInput] = useState(String(batch.quantity_available));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setQuantityInput(String(batch.quantity_available));
    setError(null);
  }, [batch]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const handleAdjust = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    const parsed = Number(quantityInput);
    if (!Number.isInteger(parsed)) {
      setError("Quantity available must be a whole number.");
      return;
    }
    if (parsed < 0) {
      setError("Quantity available cannot be negative.");
      return;
    }
    if (parsed > batch.quantity_received) {
      setError(`Quantity available cannot exceed received quantity (${batch.quantity_received}).`);
      return;
    }

    setSaving(true);
    try {
      const updated = await adjustBatchQuantity(batch.id, parsed);
      onUpdated(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update batch quantity.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="batch-detail-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-start justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
              {batch.batch_code}
            </p>
            <h2 id="batch-detail-title" className="mt-0.5 text-lg font-bold text-slate-900">
              {batch.product.name}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close batch details"
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-5 px-6 py-5 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={batch.computed_status} />
            <SellabilityBadge isSellable={batch.is_sellable} label={batch.sellability_label} />
            <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
              {formatDaysRemaining(batch.days_to_expiry)}
            </span>
          </div>

          {!batch.is_sellable && batch.computed_status === "EXPIRED" && (
            <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <p>
                <strong>Not sellable:</strong> This batch is past its expiry date (
                {batch.expiry_date}) and cannot be recommended for markdowns or bulk negotiation.
              </p>
            </div>
          )}

          <dl className="grid grid-cols-2 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
            <div>
              <dt className="text-slate-500">Category</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">{batch.product.category}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Unit</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">{batch.product.unit}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Regular Price</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                ${batch.product.regular_price}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Unit Cost</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">${batch.product.unit_cost}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Received Date</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">{batch.received_date}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Expiry Date</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">{batch.expiry_date}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Quantity Received</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                {batch.quantity_received} {batch.product.unit}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Quantity Available</dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                {batch.quantity_available} {batch.product.unit}
              </dd>
            </div>
          </dl>

          <form onSubmit={(e) => void handleAdjust(e)} className="space-y-3 border-t border-slate-200 pt-4">
            <label
              htmlFor="adjust-quantity-input"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-600"
            >
              Stock Adjustment (Available Units)
            </label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id="adjust-quantity-input"
                type="number"
                min={0}
                max={batch.quantity_received}
                step={1}
                value={quantityInput}
                onChange={(e) => setQuantityInput(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
              <button
                type="submit"
                disabled={saving}
                className="shrink-0 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-60"
              >
                {saving ? "Saving…" : "Update Stock"}
              </button>
            </div>
            <p className="text-xs text-slate-500">
              Allowed range: 0 to {batch.quantity_received} {batch.product.unit}.
            </p>
            {error && (
              <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
                {error}
              </p>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}
