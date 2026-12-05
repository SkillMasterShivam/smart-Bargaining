import { useState, type FormEvent } from "react";
import { X } from "lucide-react";
import {
  createInventoryBatch,
  createProduct,
  type InventoryBatch,
  type Product,
} from "../lib/api";

interface AddProductModalProps {
  onClose: () => void;
  onCreated: (product: Product) => void;
}

export function AddProductModal({ onClose, onCreated }: AddProductModalProps) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("Dairy");
  const [unit, setUnit] = useState("pack");
  const [regularPrice, setRegularPrice] = useState("");
  const [unitCost, setUnitCost] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (!name.trim() || !category.trim() || !unit.trim()) {
      setError("Product name, category, and unit are required.");
      return;
    }

    const priceRegex = /^\d+(\.\d{1,2})?$/;
    if (!priceRegex.test(regularPrice.trim()) || Number(regularPrice) <= 0) {
      setError("Regular price must be a positive amount with up to 2 decimal places.");
      return;
    }
    if (!priceRegex.test(unitCost.trim()) || Number(unitCost) < 0) {
      setError("Unit cost must be zero or greater with up to 2 decimal places.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await createProduct({
        name: name.trim(),
        category: category.trim(),
        unit: unit.trim(),
        regular_price: regularPrice.trim(),
        unit_cost: unitCost.trim(),
        active: true,
      });
      onCreated(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create product.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="add-product-title"
    >
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <h2 id="add-product-title" className="text-base font-bold text-slate-900">
            Add Product
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close add product form"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 px-6 py-5 text-sm">
          <div>
            <label htmlFor="product-name" className="block text-xs font-semibold text-slate-700">
              Product Name
            </label>
            <input
              id="product-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Fresh Almond Milk 1L"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="product-category"
                className="block text-xs font-semibold text-slate-700"
              >
                Category
              </label>
              <input
                id="product-category"
                type="text"
                required
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                list="category-suggestions"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
              <datalist id="category-suggestions">
                <option value="Dairy" />
                <option value="Bakery" />
                <option value="Produce" />
                <option value="Beverages" />
                <option value="Deli" />
              </datalist>
            </div>

            <div>
              <label htmlFor="product-unit" className="block text-xs font-semibold text-slate-700">
                Unit
              </label>
              <input
                id="product-unit"
                type="text"
                required
                value={unit}
                onChange={(e) => setUnit(e.target.value)}
                placeholder="carton, loaf, pack"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="product-regular-price"
                className="block text-xs font-semibold text-slate-700"
              >
                Regular Price
              </label>
              <input
                id="product-regular-price"
                type="text"
                inputMode="decimal"
                required
                value={regularPrice}
                onChange={(e) => setRegularPrice(e.target.value)}
                placeholder="4.50"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>

            <div>
              <label
                htmlFor="product-unit-cost"
                className="block text-xs font-semibold text-slate-700"
              >
                Unit Cost
              </label>
              <input
                id="product-unit-cost"
                type="text"
                inputMode="decimal"
                required
                value={unitCost}
                onChange={(e) => setUnitCost(e.target.value)}
                placeholder="2.30"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              {submitting ? "Creating…" : "Save Product"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

interface AddBatchModalProps {
  products: Product[];
  defaultReferenceDate?: string;
  onClose: () => void;
  onCreated: (batch: InventoryBatch) => void;
}

export function AddBatchModal({
  products,
  defaultReferenceDate,
  onClose,
  onCreated,
}: AddBatchModalProps) {
  const todayIso = defaultReferenceDate || new Date().toISOString().slice(0, 10);

  const [productId, setProductId] = useState(products[0] ? String(products[0].id) : "");
  const [batchCode, setBatchCode] = useState("");
  const [receivedDate, setReceivedDate] = useState(todayIso);
  const [expiryDate, setExpiryDate] = useState(todayIso);
  const [quantityReceived, setQuantityReceived] = useState("20");
  const [quantityAvailable, setQuantityAvailable] = useState("20");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (!productId) {
      setError("Please select a product before adding a batch.");
      return;
    }
    if (!batchCode.trim()) {
      setError("Batch code is required.");
      return;
    }
    if (expiryDate < receivedDate) {
      setError("Expiry date cannot be earlier than received date.");
      return;
    }
    if (expiryDate < todayIso) {
      setError(`New batches cannot already be expired (must be on or after ${todayIso}).`);
      return;
    }

    const receivedQty = Number(quantityReceived);
    const availableQty = Number(quantityAvailable);
    if (!Number.isInteger(receivedQty) || receivedQty <= 0) {
      setError("Quantity received must be a positive whole number.");
      return;
    }
    if (!Number.isInteger(availableQty) || availableQty < 0) {
      setError("Quantity available cannot be negative.");
      return;
    }
    if (availableQty > receivedQty) {
      setError("Quantity available cannot exceed quantity received.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await createInventoryBatch({
        product_id: Number(productId),
        batch_code: batchCode.trim(),
        received_date: receivedDate,
        expiry_date: expiryDate,
        quantity_received: receivedQty,
        quantity_available: availableQty,
      });
      onCreated(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create inventory batch.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="add-batch-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <h2 id="add-batch-title" className="text-base font-bold text-slate-900">
            Add Inventory Batch
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close add batch form"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 px-6 py-5 text-sm">
          <div>
            <label htmlFor="batch-product" className="block text-xs font-semibold text-slate-700">
              Product
            </label>
            <select
              id="batch-product"
              required
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
            >
              {products.length === 0 && <option value="">No products available — add one first</option>}
              {products.map((product) => (
                <option key={product.id} value={product.id}>
                  {product.name} ({product.category})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="batch-code" className="block text-xs font-semibold text-slate-700">
              Batch Code
            </label>
            <input
              id="batch-code"
              type="text"
              required
              value={batchCode}
              onChange={(e) => setBatchCode(e.target.value)}
              placeholder="e.g., LOT-2026-104"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="batch-received-date" className="block text-xs font-semibold text-slate-700">
                Received Date
              </label>
              <input
                id="batch-received-date"
                type="date"
                required
                value={receivedDate}
                onChange={(e) => setReceivedDate(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>

            <div>
              <label htmlFor="batch-expiry-date" className="block text-xs font-semibold text-slate-700">
                Expiry Date
              </label>
              <input
                id="batch-expiry-date"
                type="date"
                required
                value={expiryDate}
                onChange={(e) => setExpiryDate(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="batch-qty-received" className="block text-xs font-semibold text-slate-700">
                Quantity Received
              </label>
              <input
                id="batch-qty-received"
                type="number"
                min={1}
                step={1}
                required
                value={quantityReceived}
                onChange={(e) => setQuantityReceived(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>

            <div>
              <label htmlFor="batch-qty-available" className="block text-xs font-semibold text-slate-700">
                Quantity Available
              </label>
              <input
                id="batch-qty-available"
                type="number"
                min={0}
                step={1}
                required
                value={quantityAvailable}
                onChange={(e) => setQuantityAvailable(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-600/20"
              />
            </div>
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || products.length === 0}
              className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              {submitting ? "Creating…" : "Save Batch"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
