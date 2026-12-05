from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import InventoryBatch, Product
from app.models.enums import BatchStatus, ComputedInventoryStatus

SortField = Literal["expiry_date", "quantity_available", "product_name"]
SortOrder = Literal["asc", "desc"]

DEMO_BATCH_PREFIX = "DEMO-"


@dataclass(frozen=True)
class ExpiryEvaluation:
    """Computed inventory expiry state relative to a reference date."""

    days_to_expiry: int
    computed_status: ComputedInventoryStatus
    is_sellable: bool
    sellability_label: str


def evaluate_batch_expiry(
    expiry_date: date,
    quantity_available: int,
    reference_date: date,
) -> ExpiryEvaluation:
    """Compute authoritative expiry status and sellability from a reference date.

    Rules:
    - SOLD_OUT: quantity_available == 0
    - EXPIRED: expiry_date < reference_date
    - CRITICAL: 0 <= days_to_expiry <= 1
    - NEAR_EXPIRY: 2 <= days_to_expiry <= 3
    - FRESH: days_to_expiry > 3

    Expired and sold-out batches are never marked sellable.
    """
    days_to_expiry = (expiry_date - reference_date).days

    if quantity_available == 0:
        status = ComputedInventoryStatus.SOLD_OUT
    elif days_to_expiry < 0:
        status = ComputedInventoryStatus.EXPIRED
    elif days_to_expiry <= 1:
        status = ComputedInventoryStatus.CRITICAL
    elif days_to_expiry <= 3:
        status = ComputedInventoryStatus.NEAR_EXPIRY
    else:
        status = ComputedInventoryStatus.FRESH

    is_sellable = quantity_available > 0 and days_to_expiry >= 0
    sellability_label = "Sellable" if is_sellable else "Not sellable"

    return ExpiryEvaluation(
        days_to_expiry=days_to_expiry,
        computed_status=status,
        is_sellable=is_sellable,
        sellability_label=sellability_label,
    )


def map_computed_to_persisted_status(computed_status: ComputedInventoryStatus) -> BatchStatus:
    """Map computed status to the stored BatchStatus enum."""
    mapping = {
        ComputedInventoryStatus.FRESH: BatchStatus.ACTIVE,
        ComputedInventoryStatus.NEAR_EXPIRY: BatchStatus.NEAR_EXPIRY,
        ComputedInventoryStatus.CRITICAL: BatchStatus.NEAR_EXPIRY,
        ComputedInventoryStatus.EXPIRED: BatchStatus.EXPIRED,
        ComputedInventoryStatus.SOLD_OUT: BatchStatus.DEPLETED,
    }
    return mapping[computed_status]


def get_enriched_batches(
    db: Session,
    reference_date: date,
    *,
    status_filter: ComputedInventoryStatus | None = None,
    product_id: int | None = None,
    search: str | None = None,
    sort_by: SortField = "expiry_date",
    sort_order: SortOrder = "asc",
) -> list[tuple[InventoryBatch, ExpiryEvaluation]]:
    """Query batches with product info, compute expiry states, and apply filters/sorting."""
    stmt = select(InventoryBatch).options(joinedload(InventoryBatch.product))
    if product_id is not None:
        stmt = stmt.where(InventoryBatch.product_id == product_id)

    batches = list(db.scalars(stmt).all())
    normalized_search = search.strip().lower() if search and search.strip() else None

    results: list[tuple[InventoryBatch, ExpiryEvaluation]] = []
    for batch in batches:
        evaluation = evaluate_batch_expiry(
            expiry_date=batch.expiry_date,
            quantity_available=batch.quantity_available,
            reference_date=reference_date,
        )

        if status_filter is not None and evaluation.computed_status != status_filter:
            continue

        if normalized_search is not None:
            haystack = (
                f"{batch.batch_code} {batch.product.name} {batch.product.category}"
            ).lower()
            if normalized_search not in haystack:
                continue

        results.append((batch, evaluation))

    reverse = sort_order == "desc"
    if sort_by == "quantity_available":
        results.sort(key=lambda item: (item[0].quantity_available, item[0].expiry_date), reverse=reverse)
    elif sort_by == "product_name":
        results.sort(
            key=lambda item: (item[0].product.name.lower(), item[0].expiry_date),
            reverse=reverse,
        )
    else:
        results.sort(key=lambda item: (item[0].expiry_date, item[0].id), reverse=reverse)

    return results


def compute_dashboard_summary(db: Session, reference_date: date) -> dict[str, object]:
    """Compute database-derived inventory metrics and honest placeholders for future engines."""
    batches = list(db.scalars(select(InventoryBatch)).all())
    product_count = int(db.scalar(select(func.count(Product.id))) or 0)

    total_active_batches = 0
    total_near_expiry_units = 0
    critical_batches = 0
    near_expiry_batches = 0
    fresh_batches = 0
    sold_out_batches = 0
    expired_units = 0
    expired_batches = 0
    fresh_units = 0
    near_expiry_only_units = 0
    critical_units = 0
    has_demo_batches = False

    for batch in batches:
        if batch.batch_code.startswith(DEMO_BATCH_PREFIX):
            has_demo_batches = True

        evaluation = evaluate_batch_expiry(
            expiry_date=batch.expiry_date,
            quantity_available=batch.quantity_available,
            reference_date=reference_date,
        )

        if evaluation.computed_status == ComputedInventoryStatus.FRESH:
            fresh_batches += 1
            total_active_batches += 1
            fresh_units += batch.quantity_available
        elif evaluation.computed_status == ComputedInventoryStatus.NEAR_EXPIRY:
            near_expiry_batches += 1
            total_active_batches += 1
            near_expiry_only_units += batch.quantity_available
            if evaluation.is_sellable:
                total_near_expiry_units += batch.quantity_available
        elif evaluation.computed_status == ComputedInventoryStatus.CRITICAL:
            critical_batches += 1
            total_active_batches += 1
            critical_units += batch.quantity_available
            if evaluation.is_sellable:
                total_near_expiry_units += batch.quantity_available
        elif evaluation.computed_status == ComputedInventoryStatus.EXPIRED:
            expired_batches += 1
            expired_units += batch.quantity_available
        elif evaluation.computed_status == ComputedInventoryStatus.SOLD_OUT:
            sold_out_batches += 1

    return {
        "reference_date": reference_date,
        "total_products": product_count,
        "total_batches": len(batches),
        "total_active_batches": total_active_batches,
        "total_near_expiry_units": total_near_expiry_units,
        "critical_batches": critical_batches,
        "near_expiry_batches": near_expiry_batches,
        "fresh_batches": fresh_batches,
        "sold_out_batches": sold_out_batches,
        "expired_batches": expired_batches,
        "expired_units": expired_units,
        "fresh_units": fresh_units,
        "near_expiry_only_units": near_expiry_only_units,
        "critical_units": critical_units,
        "recommended_markdowns": 0,
        "active_negotiations": 0,
        "potential_waste_avoided": None,
        "potential_waste_avoided_note": "Available after pricing analysis.",
        "is_demo_mode": has_demo_batches,
    }
