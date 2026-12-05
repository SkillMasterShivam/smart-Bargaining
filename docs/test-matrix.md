# Test Matrix

| Area | Important scenario | Expected outcome | Verification |
|---|---|---|---|
| Inventory | Expired/sold-out lifecycle | Not sellable | pytest API/service tests; browser states |
| Inventory | Invalid product/batch quantities and dates | Validation rejects invalid payload | pytest API tests |
| Pricing | Eligible batch recommendation | Decimal-safe floor-bounded recommendation | pytest and Pricing UI test |
| Pricing | Expired, sold-out, unavailable forecast | No recommendation created | pytest |
| Comparison | Static, 20% baseline, dynamic | Three labelled estimated rows | analytics regression test and browser |
| Negotiation | Below-floor offer | Rejected; no reservation | pytest and browser |
| Negotiation | Counter/accept/idempotency | One reservation only; regular price unchanged | pytest |
| Negotiation | Stock race, cancellation, round limit | Protected closed/insufficient-stock paths | pytest |
| Analytics | Empty/loading/error/model unavailable | Honest UI state | Vitest |
| Analytics | Recommendations and sessions | Counts/status summary updates | browser verification |
| Demo reset | Tagged data only | Dry run by default; user batch retained | temporary SQLite pytest |
| Build | Type check and production bundle | Successful Vite build | `npm run build` |
