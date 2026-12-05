# BargainIQ: AI-Powered Dynamic Pricing and Negotiation System for Perishable Inventory

## Abstract

BargainIQ is an academic decision-support prototype for managing near-expiry inventory. It combines explicit expiry controls, offline demand forecasting, explainable price recommendations, deterministic bulk-buyer negotiation, and analytics. It does not publish prices automatically, complete sales, process payments, or provide food-safety advice.

## Problem and objectives

Perishable inventory loses recoverable value as its remaining shelf life falls. The project investigates whether a manager can be given understandable, safety-gated signals for stock review. Its objectives are to track batch expiry, forecast historical demand, compare permitted pricing scenarios, protect negotiation floors, reserve stock once after agreement, and present provenance-aware analytics.

## Users and architecture

Store managers are the intended demonstration users. The React/TypeScript frontend calls a FastAPI API. Inventory, pricing, negotiation, and analytics services use SQLite runtime data. Offline ML preparation/training reads local Favorita files and writes model artifacts, metrics, and a holdout chart. See `system-architecture.md`.

## Data and methodology

Synthetic `DEMO-*` products, batches, daily sales, expiry dates, and pricing/negotiation activity support reproducible demonstrations. They are fictional and policy-based. The real historical input is the locally supplied [Corporación Favorita Grocery Sales Forecasting dataset](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data). It provides sales history, not expiry, inventory, costs, negotiations, or causal price response.

The pipeline retains selected perishable observations, constructs leakage-safe historical features, and uses a chronological final 28-date holdout. A seven-day baseline is compared with the selected ML model. For one small selected perishable series, the verified holdout results are:

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Baseline | 1.8010 | 2.2945 | 0.6150 |
| ML model | 1.3233 | 1.6494 | 0.4519 |

These are historical evaluation results for one selected series only, not live-store validation or a general performance claim.

## Pricing and negotiation logic

Pricing rejects expired, sold-out, and forecast-unavailable batches. It evaluates permitted markdown candidates using `Decimal` currency arithmetic, a policy margin/discount floor, synthetic or model-labelled forecast provenance, expected recovery, and unsold risk. The static, fixed 20% markdown, and BargainIQ dynamic comparison is an estimated scenario comparison using common assumptions.

Negotiation locks the recommendation target and floor, checks current sellability and stock, permits at most three buyer-offer rounds, records each action, and caps an agreed price at the target/regular price. An accepted counteroffer reserves inventory once; it is not a payment, contract, or completed order.

## Safety, analytics, and testing

Expired inventory is never recommended or negotiated. Currency uses minor-unit/Decimal storage. Analytics distinguishes synthetic operational estimates and inventory reservations from the separately labelled historical model evaluation. The test suite covers expiry, validation, pricing floors, counteroffer bounds, idempotency, stock races, cancellation, frontend states, and safe demo reset. The test matrix is in `test-matrix.md`.

## Results, limitations, and future scope

The prototype provides a complete local demonstration path: inventory lifecycle, policy-gated recommendation, comparison, rejection/counteroffer, reservation accounting, and reporting. It does not demonstrate measured waste reduction or actual revenue. Current limitations include synthetic operational data, one selected historical series, no learned elasticity, no live safety validation, and no retailer/payment integration. Future work is listed in `limitations-and-future-scope.md`.

## Conclusion

BargainIQ demonstrates how ML-derived historical demand signals can be paired with strict, explainable business rules for a safer perishable-inventory workflow. Its claims remain intentionally limited to the local prototype and documented historical evaluation.

## References

1. [Corporación Favorita Grocery Sales Forecasting](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data).
2. [FastAPI documentation](https://fastapi.tiangolo.com/).
3. [SQLAlchemy documentation](https://docs.sqlalchemy.org/).
4. [scikit-learn documentation](https://scikit-learn.org/stable/).
