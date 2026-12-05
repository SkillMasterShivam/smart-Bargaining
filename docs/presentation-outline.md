# Presentation Outline

1. **BargainIQ** — AI-powered dynamic pricing and safe negotiation for perishables. Visual: product/dashboard. Note: state the academic decision-support scope.
2. **Problem statement** — avoidable near-expiry waste and limited decision time. Visual: expiry timeline. Note: not a food-safety tool.
3. **Why it matters** — unsold perishables create waste and recovery pressure. Visual: simple lifecycle. Note: no claimed measured savings.
4. **Solution** — inventory, forecast-informed pricing, safe negotiation, analytics. Visual: workflow.
5. **Architecture** — React, FastAPI, SQLite, offline ML. Visual: `system-architecture.md` diagram.
6. **Data and model** — synthetic demo batches versus selected Favorita history. Visual: provenance split.
7. **Evaluation** — baseline/ML MAE 1.8010/1.3233, RMSE 2.2945/1.6494, WAPE 0.6150/0.4519. Visual: holdout chart. Note: one selected series only.
8. **Pricing logic** — expiry gate, Decimal floor, candidate recovery comparison. Visual: strategy table.
9. **Negotiation safety** — locked floor/target, three rounds, audit trail, idempotent reservation. Visual: offer sequence.
10. **Analytics and demo** — estimates separated from historical evaluation. Visual: Analytics page.
11. **Limitations/future scope** — synthetic demo and no learned elasticity. Visual: two-column table.
12. **Conclusion** — explainable, safe foundation for further validation. Visual: summary flow.
