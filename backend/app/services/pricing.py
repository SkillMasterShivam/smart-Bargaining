"""Pure, Decimal-safe, expiry-gated pricing decision logic."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP

from app.core.pricing_policy import PricingPolicy
from app.models.entities import InventoryBatch
from app.models.enums import WasteRisk
from app.services.forecast_estimates import ForecastEstimate
from app.services.inventory import ExpiryEvaluation

_CENT = Decimal("0.01")
_HUNDRED = Decimal("100")


@dataclass(frozen=True)
class CandidatePrice:
    candidate_price: Decimal
    discount_percentage: Decimal
    projected_daily_demand: int
    projected_sell_through: Decimal
    expected_units_sold: int
    expected_unsold_units: int
    expected_revenue: Decimal
    expected_product_cost: Decimal
    expected_disposal_cost: Decimal
    expected_net_recovery: Decimal


@dataclass(frozen=True)
class PricingDecision:
    minimum_allowed_price: Decimal
    selected: CandidatePrice
    candidates: tuple[CandidatePrice, ...]
    waste_risk: WasteRisk
    explanation: str


class PricingEligibilityError(ValueError):
    pass


def _money(value: Decimal) -> Decimal:
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def _minimum_allowed_price(regular_price: Decimal, unit_cost: Decimal, policy: PricingPolicy) -> Decimal:
    margin_floor = unit_cost * (Decimal("1") + policy.minimum_margin)
    max_discount_floor = regular_price * (Decimal("1") - policy.maximum_discount / _HUNDRED)
    return _money(max(margin_floor, max_discount_floor))


def _waste_risk(unsold: int, available: int, days_to_expiry: int) -> WasteRisk:
    if unsold == 0:
        return WasteRisk.LOW
    ratio = Decimal(unsold) / Decimal(available)
    if days_to_expiry <= 1 or ratio >= Decimal("0.70"):
        return WasteRisk.CRITICAL
    if ratio >= Decimal("0.35"):
        return WasteRisk.HIGH
    return WasteRisk.MEDIUM


def evaluate_pricing_decision(
    batch: InventoryBatch,
    expiry: ExpiryEvaluation,
    forecast: ForecastEstimate,
    policy: PricingPolicy,
) -> PricingDecision:
    """Evaluate permitted candidate markdowns and choose highest expected net recovery."""
    if not expiry.is_sellable:
        raise PricingEligibilityError("Expired or sold-out inventory is never eligible for pricing.")
    if not forecast.available or forecast.expected_daily_demand is None:
        raise PricingEligibilityError("A validated demand estimate is required before pricing.")
    if forecast.expected_daily_demand < 0:
        raise PricingEligibilityError("Expected daily demand cannot be negative.")

    regular_price = batch.product.regular_price
    unit_cost = batch.product.unit_cost
    minimum_price = _minimum_allowed_price(regular_price, unit_cost, policy)
    days_for_sale = max(1, expiry.days_to_expiry + 1)
    candidates: list[CandidatePrice] = []
    for discount in policy.candidate_discounts:
        if discount > policy.maximum_discount:
            continue
        candidate_price = _money(regular_price * (Decimal("1") - discount / _HUNDRED))
        if candidate_price < minimum_price or candidate_price > regular_price:
            continue
        lift = Decimal("1") + discount * policy.demand_lift_per_discount_percent
        projected_demand = max(
            0,
            int((Decimal(forecast.expected_daily_demand) * lift).to_integral_value(rounding=ROUND_FLOOR)),
        )
        projected_sell_through = Decimal(projected_demand * days_for_sale)
        expected_sold = min(batch.quantity_available, int(projected_sell_through))
        expected_unsold = batch.quantity_available - expected_sold
        revenue = _money(Decimal(expected_sold) * candidate_price)
        product_cost = _money(Decimal(expected_sold) * unit_cost)
        disposal_cost = _money(Decimal(expected_unsold) * policy.disposal_cost_per_unsold_unit)
        candidates.append(
            CandidatePrice(
                candidate_price=candidate_price,
                discount_percentage=discount,
                projected_daily_demand=projected_demand,
                projected_sell_through=projected_sell_through,
                expected_units_sold=expected_sold,
                expected_unsold_units=expected_unsold,
                expected_revenue=revenue,
                expected_product_cost=product_cost,
                expected_disposal_cost=disposal_cost,
                expected_net_recovery=_money(revenue - product_cost - disposal_cost),
            )
        )
    if not candidates:
        raise PricingEligibilityError("No candidate price satisfies the configured price floor.")
    selected = max(
        candidates,
        key=lambda item: (item.expected_net_recovery, item.expected_units_sold, item.candidate_price),
    )
    risk = _waste_risk(selected.expected_unsold_units, batch.quantity_available, expiry.days_to_expiry)
    explanation = (
        f"Selected {selected.discount_percentage}% markdown because it has the highest estimated net "
        f"recovery among {len(candidates)} policy-permitted candidates. It uses {forecast.forecast_source.value} "
        f"demand of {forecast.expected_daily_demand} units/day across {days_for_sale} sale day(s); "
        f"{selected.expected_unsold_units} unit(s) may remain. This is a recommendation only and does not "
        "change the product's selling price."
    )
    return PricingDecision(minimum_price, selected, tuple(candidates), risk, explanation)
