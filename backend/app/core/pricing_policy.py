"""Visible, environment-configurable policy inputs for pricing decisions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.core.config import Settings


@dataclass(frozen=True)
class PricingPolicy:
    minimum_margin: Decimal
    maximum_discount: Decimal
    disposal_cost_per_unsold_unit: Decimal
    demand_lift_per_discount_percent: Decimal
    candidate_discounts: tuple[Decimal, ...]


DEFAULT_CANDIDATE_DISCOUNTS = tuple(Decimal(value) for value in range(0, 41, 5))


def get_pricing_policy(settings: Settings) -> PricingPolicy:
    return PricingPolicy(
        minimum_margin=settings.pricing_minimum_margin,
        maximum_discount=settings.pricing_maximum_discount,
        disposal_cost_per_unsold_unit=settings.pricing_disposal_cost_per_unit,
        demand_lift_per_discount_percent=settings.pricing_demand_lift_per_discount_percent,
        candidate_discounts=DEFAULT_CANDIDATE_DISCOUNTS,
    )
