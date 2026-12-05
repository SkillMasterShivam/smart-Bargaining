# AGENTS.md — BargainIQ Engineering Rules

These rules apply to all contributors and coding agents working in the BargainIQ repository.

## Core Engineering Rules
1. **Type Safety**: Use strict TypeScript in `frontend/` and typed Python (Python 3.11+ type hints + Pydantic/SQLAlchemy 2.0) in `backend/` and `ml/`.
2. **No Hard-Coded Secrets**: Never hard-code secrets, credentials, or API keys in source code. Load configuration through environment variables (see `.env.example`).
3. **Expiry Safety Constraint**: Never recommend, price, or negotiate the sale of expired inventory (`expiry_date < current_date` or expired batch status). Expired stock must only be marked expired/written off.
4. **Strict Separation of Concerns**: Keep ML forecasting (`ml/`), business/pricing/negotiation rules (`backend/app/services/`), HTTP API routing (`backend/app/api/`), database models (`backend/app/models/`), and UI components (`frontend/src/`) cleanly separated.
5. **Exact Currency Arithmetic**: Always use `Decimal` or integer minor units (paise/cents) for monetary values (`regular_price`, `unit_cost`, `selling_price`, `recommended_price`, `minimum_allowed_price`, `offered_price`). Never use floating-point numbers for currency.
6. **Test Coverage for Business Logic**: Add or update `pytest` (backend) or `Vitest` (frontend) tests whenever business logic, models, or API contracts are added or changed.
7. **Documented Simulation Assumptions**: Keep all simulated-data assumptions explicitly documented in `docs/data-assumptions.md`.
8. **Honest Reporting & Claims**: Never present simulated or placeholder data as real store outcomes, and never fabricate model training metrics or performance claims.
