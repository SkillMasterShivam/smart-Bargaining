"""Idempotent synthetic demo data seeder for BargainIQ.

Usage:
    python -m app.seed_demo --reference-date 2026-11-28

All seeded products and inventory batches are strictly synthetic and intended
for local development and academic demonstration only.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, init_db
from app.models.entities import DailySales, InventoryBatch, Product
from app.services.inventory import (
    DEMO_BATCH_PREFIX,
    evaluate_batch_expiry,
    map_computed_to_persisted_status,
)


@dataclass(frozen=True)
class DemoProductSpec:
    name: str
    category: str
    unit: str
    regular_price: Decimal
    unit_cost: Decimal


@dataclass(frozen=True)
class DemoBatchSpec:
    product_name: str
    batch_code: str
    received_offset_days: int
    expiry_offset_days: int
    quantity_received: int
    quantity_available: int


DEMO_PRODUCTS: tuple[DemoProductSpec, ...] = (
    DemoProductSpec("Meadowbrook Whole Milk 1L", "Dairy", "carton", Decimal("3.99"), Decimal("2.20")),
    DemoProductSpec("Harborview Greek Yogurt 500g", "Dairy", "tub", Decimal("4.50"), Decimal("2.40")),
    DemoProductSpec("Briarwood Sourdough Loaf", "Bakery", "loaf", Decimal("5.25"), Decimal("2.10")),
    DemoProductSpec("Greenleaf Caesar Salad Kit", "Produce", "pack", Decimal("4.75"), Decimal("2.35")),
    DemoProductSpec("Oakridge Farmhouse Cheddar 250g", "Dairy", "block", Decimal("6.40"), Decimal("3.80")),
    DemoProductSpec("Suncrest Strawberries 400g", "Produce", "punnet", Decimal("4.20"), Decimal("2.30")),
    DemoProductSpec("Orchard Cold-Pressed Orange Juice 750ml", "Beverages", "bottle", Decimal("4.80"), Decimal("2.50")),
)

DEMO_BATCHES: tuple[DemoBatchSpec, ...] = (
    # CRITICAL (0 to 1 days remaining)
    DemoBatchSpec("Meadowbrook Whole Milk 1L", f"{DEMO_BATCH_PREFIX}MILK-001", -3, 1, 36, 24),
    DemoBatchSpec("Harborview Greek Yogurt 500g", f"{DEMO_BATCH_PREFIX}YOG-001", -5, 0, 24, 14),
    # NEAR_EXPIRY (2 to 3 days remaining)
    DemoBatchSpec("Briarwood Sourdough Loaf", f"{DEMO_BATCH_PREFIX}BRD-001", -1, 2, 28, 18),
    DemoBatchSpec("Greenleaf Caesar Salad Kit", f"{DEMO_BATCH_PREFIX}SLD-001", -2, 3, 30, 22),
    # FRESH (> 3 days remaining)
    DemoBatchSpec("Oakridge Farmhouse Cheddar 250g", f"{DEMO_BATCH_PREFIX}CHS-001", -3, 9, 40, 35),
    DemoBatchSpec("Suncrest Strawberries 400g", f"{DEMO_BATCH_PREFIX}STR-001", -1, 5, 48, 42),
    # SOLD_OUT (0 units available)
    DemoBatchSpec("Orchard Cold-Pressed Orange Juice 750ml", f"{DEMO_BATCH_PREFIX}JUC-001", -3, 4, 18, 0),
    # EXPIRED (expiry_date < reference_date, non-sellable)
    DemoBatchSpec("Briarwood Sourdough Loaf", f"{DEMO_BATCH_PREFIX}BRD-EXP", -6, -1, 16, 6),
    DemoBatchSpec("Harborview Greek Yogurt 500g", f"{DEMO_BATCH_PREFIX}YOG-EXP", -8, -3, 20, 9),
)

# These are intentionally synthetic demand examples for UI and pricing-policy tests only.
DEMO_DAILY_UNITS: dict[str, tuple[int, ...]] = {
    "Meadowbrook Whole Milk 1L": (10, 11, 9, 12, 10, 11, 13),
    "Harborview Greek Yogurt 500g": (5, 6, 5, 7, 6, 5, 6),
    "Briarwood Sourdough Loaf": (8, 7, 9, 8, 7, 8, 9),
    "Greenleaf Caesar Salad Kit": (4, 5, 4, 6, 5, 4, 5),
    "Oakridge Farmhouse Cheddar 250g": (3, 4, 3, 3, 4, 3, 4),
    "Suncrest Strawberries 400g": (7, 8, 6, 7, 8, 7, 6),
    "Orchard Cold-Pressed Orange Juice 750ml": (4, 4, 5, 4, 5, 4, 4),
}


def seed_demo_data(
    db: Session,
    reference_date: date,
    *,
    reset_demo: bool = False,
) -> dict[str, int]:
    """Seed synthetic demo products and batches idempotently without touching user data."""
    if reset_demo:
        demo_batches = list(
            db.scalars(
                select(InventoryBatch).where(InventoryBatch.batch_code.like(f"{DEMO_BATCH_PREFIX}%"))
            ).all()
        )
        for batch in demo_batches:
            db.delete(batch)
        db.flush()

    products_created = 0
    batches_created = 0
    batches_skipped = 0
    sales_created = 0

    product_by_name: dict[str, Product] = {
        p.name: p for p in db.scalars(select(Product)).all()
    }

    for spec in DEMO_PRODUCTS:
        if spec.name in product_by_name:
            continue
        product = Product(
            name=spec.name,
            category=spec.category,
            unit=spec.unit,
            regular_price=spec.regular_price,
            unit_cost=spec.unit_cost,
            active=True,
        )
        db.add(product)
        db.flush()
        product_by_name[spec.name] = product
        products_created += 1

    existing_codes = set(db.scalars(select(InventoryBatch.batch_code)).all())

    for batch_spec in DEMO_BATCHES:
        if batch_spec.batch_code in existing_codes:
            batches_skipped += 1
            continue

        product = product_by_name[batch_spec.product_name]
        received_date = reference_date + timedelta(days=batch_spec.received_offset_days)
        expiry_date = reference_date + timedelta(days=batch_spec.expiry_offset_days)
        evaluation = evaluate_batch_expiry(
            expiry_date=expiry_date,
            quantity_available=batch_spec.quantity_available,
            reference_date=reference_date,
        )

        batch = InventoryBatch(
            product_id=product.id,
            batch_code=batch_spec.batch_code,
            received_date=received_date,
            expiry_date=expiry_date,
            quantity_received=batch_spec.quantity_received,
            quantity_available=batch_spec.quantity_available,
            status=map_computed_to_persisted_status(evaluation.computed_status),
        )
        db.add(batch)
        existing_codes.add(batch_spec.batch_code)
        batches_created += 1

    for product_name, units_by_day in DEMO_DAILY_UNITS.items():
        product = product_by_name[product_name]
        for day_offset, units_sold in enumerate(units_by_day, start=1):
            sale_date = reference_date - timedelta(days=day_offset)
            existing_sale = db.scalar(
                select(DailySales).where(
                    DailySales.product_id == product.id,
                    DailySales.date == sale_date,
                )
            )
            if existing_sale is not None:
                continue
            db.add(
                DailySales(
                    product_id=product.id,
                    date=sale_date,
                    units_sold=units_sold,
                    selling_price=product.regular_price,
                    promotion_flag=False,
                    is_synthetic=True,
                )
            )
            sales_created += 1

    db.commit()
    return {
        "products_created": products_created,
        "batches_created": batches_created,
        "batches_skipped": batches_skipped,
        "synthetic_sales_created": sales_created,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed synthetic, reproducible demo inventory data for BargainIQ."
    )
    parser.add_argument(
        "--reference-date",
        type=date.fromisoformat,
        default=date.today(),
        help="ISO reference date (YYYY-MM-DD) for computing demo received/expiry dates.",
    )
    parser.add_argument(
        "--reset-demo",
        action="store_true",
        help="Deprecated: use app.reset_demo for an inspected, confirmed reset instead.",
    )
    parser.add_argument(
        "--confirm-demo-reset",
        action="store_true",
        help="Required with --reset-demo; use app.reset_demo for dry-run details first.",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.reset_demo and not args.confirm_demo_reset:
        raise SystemExit("Refusing reset without --confirm-demo-reset. First run: python -m app.reset_demo")
    init_db()
    with SessionLocal() as db:
        summary = seed_demo_data(db, args.reference_date, reset_demo=args.reset_demo)

    print(
        f"[BargainIQ Demo Seed] reference_date={args.reference_date.isoformat()} | "
        f"products_created={summary['products_created']} | "
        f"batches_created={summary['batches_created']} | "
        f"batches_skipped={summary['batches_skipped']}"
    )
    print(
        "Notice: Seeded records are synthetic and for local demonstration only; "
        "shelf-life intervals do not represent food-safety guidance."
    )


if __name__ == "__main__":
    main()
