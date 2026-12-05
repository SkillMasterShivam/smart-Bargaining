"""Truthful demand-estimate sources for pricing; no implicit Favorita mapping."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_CEILING

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import DailySales, InventoryBatch
from app.models.enums import ForecastSource
from app.services.inventory import DEMO_BATCH_PREFIX


@dataclass(frozen=True)
class ForecastEstimate:
    expected_daily_demand: int | None
    forecast_source: ForecastSource
    created_at: datetime
    available: bool
    note: str


def get_forecast_estimate(db: Session, batch: InventoryBatch, reference_date: date) -> ForecastEstimate:
    """Return an explicit source; saved ML artifacts are never auto-mapped to catalog items."""
    sales = list(
        db.scalars(
            select(DailySales)
            .where(DailySales.product_id == batch.product_id, DailySales.date <= reference_date)
            .order_by(DailySales.date.desc())
            .limit(7)
        ).all()
    )
    now = datetime.now(timezone.utc)
    if not sales:
        return ForecastEstimate(
            expected_daily_demand=None,
            forecast_source=ForecastSource.UNAVAILABLE,
            created_at=now,
            available=False,
            note=(
                "No compatible configured model mapping or local sales history is available for this "
                "batch, so BargainIQ will not generate a recommendation."
            ),
        )

    demand = int(
        (sum(Decimal(row.units_sold) for row in sales) / Decimal(len(sales))).to_integral_value(
            rounding=ROUND_CEILING
        )
    )
    if batch.batch_code.startswith(DEMO_BATCH_PREFIX) and all(row.is_synthetic for row in sales):
        return ForecastEstimate(
            expected_daily_demand=demand,
            forecast_source=ForecastSource.SYNTHETIC_DEMO,
            created_at=now,
            available=True,
            note=(
                "Synthetic demo forecast derived from seeded synthetic daily sales; it is not a "
                "real store observation or ML prediction."
            ),
        )
    if any(not row.is_synthetic for row in sales):
        return ForecastEstimate(
            expected_daily_demand=demand,
            forecast_source=ForecastSource.HISTORICAL_BASELINE,
            created_at=now,
            available=True,
            note="Historical baseline: rounded-up average of the latest seven local daily-sales records.",
        )
    return ForecastEstimate(
        expected_daily_demand=None,
        forecast_source=ForecastSource.UNAVAILABLE,
        created_at=now,
        available=False,
        note="Synthetic sales history is only permitted for explicitly seeded DEMO-* batches.",
    )
