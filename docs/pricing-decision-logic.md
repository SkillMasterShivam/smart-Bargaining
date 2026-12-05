# Pricing Decision Logic

## Objective and safety boundary

BargainIQ compares permitted markdown candidates for one sellable inventory batch and recommends the candidate with the highest estimated net recovery. It is a manager-review aid only: generating or approving a recommendation never changes `Product.regular_price`, publishes a price, or sells inventory. Expired and sold-out batches are rejected before forecast or price evaluation.

## Inputs and policy

The engine uses the regular price, unit cost, available quantity, days to expiry, an explicit demand estimate, and these environment-configurable defaults: 0% minimum margin, 40% maximum discount, zero disposal cost per unsold unit, and 0.0125 demand-lift factor per discount percentage point. Candidate markdowns are 0% through 40% in 5% increments. The demand-lift value is a visible policy assumption; it is not a price-elasticity model.

The minimum price is the greater of `unit_cost × (1 + minimum_margin)` and `regular_price × (1 - maximum_discount)`. Candidates below that floor or above regular price are excluded.

## Calculation

For each candidate, projected daily demand is expected daily demand times the policy lift. The sale horizon includes today and the expiry date. Expected sold units are capped at the available quantity; expected unsold units are the remainder.

`expected net recovery = expected units sold × candidate price − expected units sold × unit cost − expected unsold units × disposal cost`

All money is fixed-point `Decimal` stored as integer minor units. Candidate comparisons, policy floor, forecast provenance, explanation, and review state are persisted with the recommendation.

## Forecast provenance

- `model`: reserved for an explicitly configured, compatible source-series mapping. A model artifact alone is never enough.
- `historical_baseline`: rounded-up average of the last seven non-synthetic local `DailySales` records.
- `synthetic_demo`: seeded synthetic history for a `DEMO-*` batch, visibly labelled in API/UI.
- `unavailable`: no recommendation is created.

Favorita data has no batch expiry, on-hand stock, cost, disposal cost, negotiated offer, or observed price-elasticity data. It is not joined to BargainIQ demo inventory.

## Limitations

Expected revenue, recovery, units sold, and waste risk are estimates—not actual outcomes, savings, or guarantees. The policy does not determine food safety or exact shelf life. Managers remain responsible for review and any separate operational pricing action.
