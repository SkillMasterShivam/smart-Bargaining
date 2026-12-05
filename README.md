# BargainIQ

**AI-assisted dynamic pricing and safe bulk negotiation for near-expiry inventory.**

BargainIQ is a third-year AI/ML mini-project built as an explainable supermarket decision-support application.

---

## Current Scope (Prompt 6 — Analytics and Safe Negotiation)

Implemented so far:
- **Foundation (Prompt 1)**: Monorepo structure, FastAPI + SQLite initialization, ORM entities with `CurrencyDecimal` minor-unit storage, `GET /health`, and React + Tailwind dashboard shell.
- **Inventory Management (Prompt 2)**:
  - Authoritative backend expiry service (`FRESH`, `NEAR_EXPIRY`, `CRITICAL`, `EXPIRED`, `SOLD_OUT`) computing `days_to_expiry`, `computed_status`, and `is_sellable` (expired stock is always `"Not sellable"`).
  - REST APIs: `GET/POST /api/products`, `GET/POST /api/inventory/batches` (with status/product/search filters & sorting), `GET /api/inventory/batches/{batch_id}`, `PATCH /api/inventory/batches/{batch_id}/quantity`, and `GET /api/dashboard/summary`.
  - Idempotent synthetic demo seeder (`python -m app.seed_demo --reference-date YYYY-MM-DD`).
  - Full React Inventory module (summary cards, search, status filter pills, sort controls, responsive table/cards, batch detail & stock adjustment modal, Add Product / Add Batch forms) and database-backed Dashboard KPIs.
  - **Demand forecasting foundation (Prompt 3)**: local-only Favorita dataset preparation, leakage-safe historical features, a seven-day baseline, chronological holdout evaluation, a scikit-learn model artifact, and a read-only model-status endpoint. This forecasts demand only; it does not model food safety, expiry, or price elasticity.
  - **Pricing decision support (Prompt 4)**: expiry-gated candidate markdown comparison, Decimal-safe recovery calculations, visible policy assumptions, explicit forecast provenance, and manager-only approval/rejection. Recommendations never change actual product prices automatically.
  - **Safe bulk negotiation (Prompt 5)**: deterministic, floor-protected buyer offers with expiry and stock checks, an auditable offer history, a three-round limit, and idempotent inventory reservations. A reservation is never a payment, contract, or completed sale.
  - **Analytics (Prompt 6)**: API-backed operational counts, estimated strategy comparison, reservation-only negotiation insights, and separately labelled historical demand-model evaluation. The Analytics page does not report simulated figures as real store outcomes.

Not implemented yet (deferred to upcoming prompts):
- Authentication, payments, or external LLM APIs.

## Architecture and Data Boundaries

The React frontend calls a FastAPI application backed by SQLite. Inventory, pricing, negotiation, and analytics operate on local runtime data. Offline ML preparation/training reads locally supplied Favorita files and writes artifacts under `ml/`. Synthetic `DEMO-*` batches are never training data. Historical model metrics apply to one selected series only; demo pricing, recovery, and negotiations are estimates rather than measured outcomes.

---

## Prerequisites

- **Python**: 3.11+ (verified with Python 3.12)
- **Node.js & npm**: Node 20+ and npm 10+ (verified with Node v22, npm 10.9)

---

## Project Structure

```text
BargainIQ/
├── frontend/               # React + Vite + TypeScript + Tailwind CSS dashboard & inventory UI
├── backend/                # FastAPI routes, inventory expiry service, ORM models, seed_demo
├── data/
│   ├── raw/                # Unmodified external datasets (future prompts)
│   ├── processed/          # Cleaned feature datasets (future prompts)
│   └── generated/          # Reproducibly simulated artifacts (future prompts)
├── ml/                     # Demand forecasting pipeline (future prompts)
├── docs/
│   ├── architecture.md
│   └── data-assumptions.md
├── tests/
│   └── backend/            # Pytest suite for health, models, expiry rules, APIs, and seeder
├── AGENTS.md               # Persistent engineering rules
├── README.md
├── .gitignore
└── .env.example
```

---

## Local Setup & Commands

### 1. Environment Configuration (Optional)
Copy `.env.example` to `.env` if you want to override defaults:
```powershell
Copy-Item .env.example .env
```

### 2. Backend Setup, Demo Seeding & Run (FastAPI + SQLite)
Create and activate a virtual environment inside `backend/`, install dependencies, optionally seed synthetic demo data, and start Uvicorn:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Optional: seed clearly labelled synthetic demo products & batches
# (idempotent; does not remove non-demo user data)
python -m app.seed_demo --reference-date 2026-11-28

# Start API server (automatically initializes SQLite tables on startup)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

> **Note on Demo Data**: Seeded products and batches are synthetic for local testing only and do not represent real store outcomes or food-safety guidance. Passing `--reset-demo` refreshes only `DEMO-*` batches without removing user-created records.

- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Dashboard summary: `http://127.0.0.1:8000/api/dashboard/summary`
- Inventory batches: `http://127.0.0.1:8000/api/inventory/batches`
- Pricing policy: `http://127.0.0.1:8000/api/pricing/policy`
- Pricing candidates: `http://127.0.0.1:8000/api/pricing/eligible-batches`
- Stored recommendations: `http://127.0.0.1:8000/api/pricing/recommendations`
- Negotiation sessions: `http://127.0.0.1:8000/api/negotiations/sessions`
- Analytics overview: `http://127.0.0.1:8000/api/analytics/overview`
- Analytics strategy comparison: `http://127.0.0.1:8000/api/analytics/pricing-comparison?batch_id=ID`
- Analytics negotiation summary: `http://127.0.0.1:8000/api/analytics/negotiation-summary`
- Analytics model-performance report: `http://127.0.0.1:8000/api/analytics/model-performance`

### 3. Frontend Setup & Run (React + Vite)
In a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

- Dashboard URL: `http://127.0.0.1:5173`

### 4. Running Tests & Production Build

**Backend and ML tests (`pytest`):**
```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests/backend tests/ml -v
```

**Frontend tests (`Vitest`) and production build:**
```powershell
cd frontend
npm test
npm run build
```

### 5. Local Demand Forecasting (Optional)

Manually download the [Corporación Favorita Grocery Sales Forecasting](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data) files and place them exactly here (the pipeline never downloads Kaggle data):

```text
data/raw/favorita/train.csv
data/raw/favorita/items.csv
```

Install the ML dependencies, prepare a small deterministic subset, then train:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r ml/requirements.txt
.\backend\.venv\Scripts\python.exe -m ml.bargainiq_ml.data_loader prepare --raw-dir data/raw/favorita --output-dir data/processed/favorita --max-series 30 --start-date 2017-01-01 --end-date 2017-08-15
.\backend\.venv\Scripts\python.exe -m ml.bargainiq_ml.train --prepared-data data/processed/favorita/prepared_sales.csv
```

If an optional Parquet engine is installed, preparation writes `prepared_sales.parquet`; pass that path to training instead. Training creates `ml/artifacts/demand_model.joblib`, `model_metadata.json`, `feature_schema.json`, and reports `metrics.json`, `metrics.md`, and `holdout_forecast.png`. `GET /api/ml/model-status` truthfully returns `not_trained` until valid local artifacts exist.

Troubleshooting: a missing-data error names both required paths and links to the manual download page. The real sales source has no expiry batches, inventory, costs, disposal, negotiation, or price-elasticity data; it is never mixed with BargainIQ's synthetic demo inventory.

### 6. Pricing Safety

`POST /api/pricing/recommendations/generate` accepts a batch ID and creates a manager-review recommendation only when the batch is sellable and has an explicit available forecast. Expired, sold-out, and forecast-unavailable batches are rejected. `approve` and `reject` update only the review state; neither changes `regular_price` nor publishes a retail price. See `docs/pricing-decision-logic.md` for policy assumptions and limitations.

### 7. Bulk Negotiation and Analytics Safety

Negotiation endpoints live under `/api/negotiations`: eligible batches, sessions, buyer offers, counteroffer acceptance, and cancellation. A session locks the current recommendation target/floor and permits at most three buyer-offer rounds. Accepted deals reserve inventory only—there is no payment, contract, delivery, or LLM-driven negotiation.

The Analytics page reads these APIs rather than inventing values in the browser. Strategy comparisons are estimated scenarios using the same persisted demand and economic assumptions; they are not actual revenue, savings, sales, or waste reduction. Historical Favorita metrics are shown separately as holdout evaluation, never live-store validation. See `docs/evaluation-methodology.md` for methodology and known limits.

### 8. Safe Demo Reset

Inspect the exact synthetic records that would be removed; this is the default and changes nothing:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.reset_demo
```

Only after reviewing that output, remove explicitly tagged `DEMO-*` batches and their dependent recommendations/negotiations:

```powershell
.\.venv\Scripts\python.exe -m app.reset_demo --confirm-demo-reset
```

The utility never selects products by name and never deletes non-demo batches or products. Do not use the confirmation command against a database you need to preserve.

## Documentation Index

- `docs/final-project-report.md` — submission-ready report
- `docs/system-architecture.md` — runtime/offline architecture diagram
- `docs/test-matrix.md` — test coverage and verification method
- `docs/limitations-and-future-scope.md` — honest scope boundaries
- `docs/presentation-outline.md` — 12-slide viva presentation plan
- `docs/viva-questions.md` — concise examiner Q&A
- `docs/final-demo-checklist.md` — setup, demonstration flow, and recovery
