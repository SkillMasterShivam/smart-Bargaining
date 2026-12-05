from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.entities import InventoryBatch, Product
from app.models.enums import ComputedInventoryStatus
from app.schemas.entities import (
    BatchQuantityUpdate,
    InventoryBatchCreate,
    InventoryBatchDetailRead,
    ProductRead,
)
from app.services.inventory import (
    ExpiryEvaluation,
    SortField,
    SortOrder,
    evaluate_batch_expiry,
    get_enriched_batches,
    map_computed_to_persisted_status,
)

router = APIRouter(prefix="/api/inventory/batches", tags=["Inventory"])


def _resolve_reference_date(
    reference_date: date | None,
    settings: Settings,
) -> date:
    return reference_date or settings.reference_date or date.today()


def _serialize_batch(
    batch: InventoryBatch,
    evaluation: ExpiryEvaluation,
    reference_date: date,
) -> InventoryBatchDetailRead:
    return InventoryBatchDetailRead(
        id=batch.id,
        product_id=batch.product_id,
        batch_code=batch.batch_code,
        received_date=batch.received_date,
        expiry_date=batch.expiry_date,
        quantity_received=batch.quantity_received,
        quantity_available=batch.quantity_available,
        status=batch.status,
        product=ProductRead.model_validate(batch.product),
        days_to_expiry=evaluation.days_to_expiry,
        computed_status=evaluation.computed_status,
        is_sellable=evaluation.is_sellable,
        sellability_label=evaluation.sellability_label,
        reference_date=reference_date,
    )


@router.get(
    "",
    response_model=list[InventoryBatchDetailRead],
    summary="List inventory batches with computed expiry statuses",
)
def list_inventory_batches(
    status_filter: ComputedInventoryStatus | None = Query(default=None, alias="status"),
    product_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None),
    sort_by: SortField = Query(default="expiry_date"),
    sort_order: SortOrder = Query(default="asc"),
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[InventoryBatchDetailRead]:
    """Return inventory batches filtered, sorted, and enriched with expiry state."""
    effective_date = _resolve_reference_date(reference_date, settings)
    enriched = get_enriched_batches(
        db,
        effective_date,
        status_filter=status_filter,
        product_id=product_id,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return [_serialize_batch(batch, evaluation, effective_date) for batch, evaluation in enriched]


@router.get(
    "/{batch_id}",
    response_model=InventoryBatchDetailRead,
    summary="Get a single inventory batch with expiry details",
)
def get_inventory_batch(
    batch_id: int,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InventoryBatchDetailRead:
    """Return one inventory batch or 404 if missing."""
    effective_date = _resolve_reference_date(reference_date, settings)
    stmt = (
        select(InventoryBatch)
        .options(joinedload(InventoryBatch.product))
        .where(InventoryBatch.id == batch_id)
    )
    batch = db.scalar(stmt)
    if batch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inventory batch {batch_id} was not found.",
        )

    evaluation = evaluate_batch_expiry(
        expiry_date=batch.expiry_date,
        quantity_available=batch.quantity_available,
        reference_date=effective_date,
    )
    return _serialize_batch(batch, evaluation, effective_date)


@router.post(
    "",
    response_model=InventoryBatchDetailRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new inventory batch",
)
def create_inventory_batch(
    payload: InventoryBatchCreate,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InventoryBatchDetailRead:
    """Create a validated inventory batch; rejects already-expired batches."""
    effective_date = _resolve_reference_date(reference_date, settings)

    product = db.get(Product, payload.product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {payload.product_id} was not found.",
        )

    existing_code = db.scalar(
        select(InventoryBatch).where(InventoryBatch.batch_code == payload.batch_code)
    )
    if existing_code is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Batch code '{payload.batch_code}' already exists.",
        )

    if payload.expiry_date < effective_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"New active batches cannot already be expired at creation "
                f"(expiry_date must be on or after {effective_date.isoformat()})."
            ),
        )

    evaluation = evaluate_batch_expiry(
        expiry_date=payload.expiry_date,
        quantity_available=payload.quantity_available,
        reference_date=effective_date,
    )

    batch = InventoryBatch(
        product_id=payload.product_id,
        batch_code=payload.batch_code,
        received_date=payload.received_date,
        expiry_date=payload.expiry_date,
        quantity_received=payload.quantity_received,
        quantity_available=payload.quantity_available,
        status=map_computed_to_persisted_status(evaluation.computed_status),
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    batch.product = product
    return _serialize_batch(batch, evaluation, effective_date)


@router.patch(
    "/{batch_id}/quantity",
    response_model=InventoryBatchDetailRead,
    summary="Adjust available stock quantity for an inventory batch",
)
def adjust_batch_quantity(
    batch_id: int,
    payload: BatchQuantityUpdate,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InventoryBatchDetailRead:
    """Update quantity_available safely without allowing negative or over-received stock."""
    effective_date = _resolve_reference_date(reference_date, settings)
    stmt = (
        select(InventoryBatch)
        .options(joinedload(InventoryBatch.product))
        .where(InventoryBatch.id == batch_id)
    )
    batch = db.scalar(stmt)
    if batch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inventory batch {batch_id} was not found.",
        )

    if payload.quantity_available > batch.quantity_received:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"quantity_available ({payload.quantity_available}) cannot exceed "
                f"quantity_received ({batch.quantity_received})."
            ),
        )

    batch.quantity_available = payload.quantity_available
    evaluation = evaluate_batch_expiry(
        expiry_date=batch.expiry_date,
        quantity_available=batch.quantity_available,
        reference_date=effective_date,
    )
    batch.status = map_computed_to_persisted_status(evaluation.computed_status)
    db.commit()
    db.refresh(batch)
    return _serialize_batch(batch, evaluation, effective_date)
