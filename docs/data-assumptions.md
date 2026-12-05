# BargainIQ Data Assumptions & Simulation Policy

## 1. Core Principle
Public supermarket datasets rarely contain both long-horizon daily retail sales and lot-level batch expiry dates together. BargainIQ therefore strictly separates:
1. **Synthetic Inventory & Batch Demo Data** (implemented in Prompt 2 for UI/workflow testing), and
2. **Real Historical Retail Sales Datasets** (planned for Prompt 3 to train demand forecasting models).

Simulated or synthetic records must never be presented as real supermarket store outcomes.

---

## 2. Synthetic Inventory Demo Data (`backend/app/seed_demo.py`)

- **Purpose**: Provide realistic, reproducible inventory batches across all lifecycle states (`FRESH`, `NEAR_EXPIRY`, `CRITICAL`, `SOLD_OUT`, `EXPIRED`) so managers and developers can test inventory filtering, expiry guardrails, and stock adjustments locally.
- **Reproducibility**:
  - Seeded via `python -m app.seed_demo --reference-date YYYY-MM-DD`.
  - Dates (`received_date`, `expiry_date`) are deterministic offsets from the chosen `--reference-date`.
  - Running the command repeatedly is idempotent: existing products and `DEMO-*` batches are skipped, and user-created records are never deleted or overwritten.
- **Explicit Disclaimers**:
  - Seeded product names (`Meadowbrook Whole Milk 1L`, `Harborview Greek Yogurt 500g`, etc.) and prices are completely fictional.
  - Shelf-life offsets (`-3` to `+9` days) are illustrative test scenarios only and **do not represent food-safety advice or regulatory storage guidance**.
  - The dashboard visibly displays: `"Demo mode: inventory records are synthetic. AI recommendations are not yet active."`
- Prompt 4 adds seven deterministic synthetic `DailySales` records for each seeded demo product. They are persisted with `is_synthetic=True` and can only produce a visibly labelled `synthetic_demo` forecast for `DEMO-*` batches. They are policy-test inputs, not real demand observations or ML predictions.

---

## 3. Real Retail Sales Dataset (`data/raw/`, `data/processed/`)

- The demand pipeline uses the locally supplied Corporación Favorita Grocery Sales Forecasting files: `data/raw/favorita/train.csv` and `data/raw/favorita/items.csv`. It uses date, store, item, unit sales, promotion status, family, class, and the source's perishability flag. Only `perishable == 1` items are retained.
- The source is real historical grocery sales data, but it **does not** contain batch-level expiry dates, current on-hand inventory, unit costs, disposal costs, negotiated offers, or causal price effects. Those fields are never fabricated or joined into the demand-training data.
- The prepared deterministic subset uses the first distinct perishable store-item series encountered in the source's stable chronological row order. This keeps local runs laptop-friendly and reproducible for an unchanged source export.
- Missing promotion values are treated as `False`; rows missing a date, store/item identifier, or sales value are excluded and reported. Duplicate daily series rows are aggregated using sales sum and promotion maximum.
- Synthetic `DEMO-*` batches are **never** mixed into ML demand training tables.

---

## 4. Data Integrity & Safety Rules
- **Expired Stock Is Never Sellable**: Any batch with `expiry_date < reference_date` is marked `EXPIRED` and `is_sellable = False` (`"Not sellable"`), and new active batches cannot be created already expired.
- **Exact Currency Precision**: Prices and costs are represented as `Decimal` values with 2 decimal places (persisted in SQLite as integer minor units).
- **Stock Bounds**: `0 <= quantity_available <= quantity_received` is enforced on creation, stock adjustments, and database check constraints.
- **Pricing Assumptions**: Markdown demand lift, disposal cost, minimum margin, and discount ceiling are configurable policy assumptions. They are not learned from Favorita and must never be described as observed price elasticity, actual savings, or guaranteed revenue.
