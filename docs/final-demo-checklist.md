# Final Demo Checklist

## Setup

1. `cd backend; .\.venv\Scripts\Activate.ps1; python -m app.seed_demo --reference-date 2026-12-03`
2. In another terminal: `cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
3. `cd frontend; npm run dev`
4. Open Dashboard, Inventory, Pricing, Negotiations, and Analytics.

## Five-to-seven minute sequence

1. Dashboard: identify synthetic-demo notice and system health.
2. Inventory: show fresh, near-expiry, critical, expired, and sold-out states.
3. Pricing: generate a recommendation for a sellable batch; explain manager review and floor.
4. Analytics: show the three estimated strategy rows and separate historical metrics.
5. Negotiation: submit a below-floor offer; show rejection and no reservation.
6. Optionally demonstrate a counteroffer/acceptance using only synthetic stock; explain that it is a reservation, not payment.
7. Return to Analytics and show updated status counts.

## Recovery

- API unavailable: check `http://127.0.0.1:8000/health` and restart Uvicorn.
- Empty demo: run the seeder with a current reference date.
- Model artifact unavailable: explain that historical metrics/chart are unavailable; do not invent them.
- Browser issue: use Swagger at `/docs` to demonstrate APIs.

`python -m app.reset_demo` is dry-run only. Never run `--confirm-demo-reset` against a database you want to keep.
