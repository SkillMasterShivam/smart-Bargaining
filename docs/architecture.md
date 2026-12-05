# BargainIQ System Architecture

## 1. Purpose
BargainIQ is an explainable decision-support web application for supermarket near-expiry inventory. It combines demand forecasting, rule-guarded dynamic markdown recommendations, safe bulk-buyer negotiation, and waste/revenue analytics.

- **Prompt 1 (Foundation)**: Monorepo layout, FastAPI + SQLite initialization, ORM models, `GET /health`, and React dashboard shell.
- **Prompt 2 (Inventory Management & Synthetic Demo Data)**: Authoritative expiry-status service, `/api/products`, `/api/inventory/batches`, `/api/dashboard/summary`, idempotent synthetic demo seeding (`app.seed_demo`), and full React Inventory & Dashboard integration.

---

## 2. Layer Responsibilities

### Frontend (`frontend/`)
- **Stack**: React, TypeScript, Vite, Tailwind CSS, React Router, Recharts.
- **Responsibilities**:
  - Render the store manager dashboard (`Dashboard`, `Inventory`, `Pricing`, `Negotiations`, `Analytics`).
  - Communicate with the FastAPI backend via `src/lib/api.ts` using fixed-point string currency inputs.
  - Display database-derived inventory summary cards, search/filter/sort controls, batch details, stock adjustment controls, and Add Product / Add Inventory Batch forms with inline validation.
  - Never compute or override expiry statuses independently; always render `computed_status`, `days_to_expiry`, and `sellability_label` returned by the backend.

### Backend API & Services (`backend/`)
- **Stack**: Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite.
- **Responsibilities**:
  - **`app/core/`**: Environment-based configuration (`Settings`, including optional `REFERENCE_DATE`) and CORS setup.
  - **`app/api/routes/`**:
    - `health.py`: `GET /health`
    - `products.py`: `GET /api/products`, `POST /api/products`
    - `inventory.py`: `GET /api/inventory/batches` (status/product/search filters & sorting), `GET /api/inventory/batches/{batch_id}`, `POST /api/inventory/batches`, `PATCH /api/inventory/batches/{batch_id}/quantity`
    - `dashboard.py`: `GET /api/dashboard/summary`
  - **`app/services/inventory.py`**: Single source of truth for expiry classification (`evaluate_batch_expiry`), batch filtering/sorting (`get_enriched_batches`), and dashboard summary aggregation (`compute_dashboard_summary`).
    - Expiry tiers relative to `reference_date`:
      - `SOLD_OUT`: `quantity_available == 0` (`is_sellable = False`)
      - `EXPIRED`: `expiry_date < reference_date` (`is_sellable = False`)
      - `CRITICAL`: `0 <= days_to_expiry <= 1` (`is_sellable = True`)
      - `NEAR_EXPIRY`: `2 <= days_to_expiry <= 3` (`is_sellable = True`)
      - `FRESH`: `days_to_expiry > 3` (`is_sellable = True`)
  - **`app/models/`**: SQLAlchemy ORM entities, enums, foreign-key constraints, and `CurrencyDecimal` integer-minor-unit column types.
  - **`app/schemas/`**: Pydantic v2 validation and serialization contracts (rejecting `float` currency values, non-positive `regular_price`, invalid dates, negative stock, and expired-at-creation batches).

### Database (`SQLite` via SQLAlchemy)
- **Active Entities**:
  - `products`: Master SKU catalog (`regular_price`, `unit_cost`, `category`, `unit`, `active`).
  - `inventory_batches`: Lot-level stock tracking (`received_date`, `expiry_date`, `quantity_received`, `quantity_available`, `status`).
- **Prepared Entities for Later Prompts**:
  - `daily_sales`, `pricing_recommendations`, `negotiation_sessions`, `negotiation_offers`.
- **Currency Representation**:
  - All monetary values are stored as exact integer minor units (paise/cents) in SQLite via `CurrencyDecimal` and exposed in Python/JSON as fixed-point `Decimal` (`0.01` precision).

### ML Forecasting, Pricing & Negotiation Engines *(Planned)*
- **ML Forecasting (`ml/`)**: Offline demand-forecasting pipeline trained on real retail sales (`data/raw/` -> `data/processed/`).
- **Dynamic Pricing Engine**: Will recommend markdown prices above store-defined cost/margin floors for sellable near-expiry stock only.
- **Safe Bulk Negotiation Engine**: Will evaluate buyer offers against price floors and non-expired sellable inventory.

---

## 3. Current Request Flow

```text
React Dashboard & Inventory UI (Vite/TS)
        │  HTTP / JSON (/api/*, /health)
        ▼
FastAPI Routes (app/api/routes/)
        │
        ├──▶ Inventory Service (app/services/inventory.py)
        │      • Single source of truth for expiry status & sellability
        │      • Search, filter, sort, and dashboard aggregations
        │
        └──▶ SQLAlchemy ORM (app/models/) ──▶ SQLite (bargainiq.db)
```
