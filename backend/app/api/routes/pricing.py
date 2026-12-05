"""Review-only pricing recommendation HTTP API."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.routes.inventory import _serialize_batch
from app.core.config import Settings, get_settings
from app.core.pricing_policy import get_pricing_policy
from app.db.session import get_db
from app.models.entities import InventoryBatch, PricingRecommendation
from app.models.enums import PricingDecisionStatus
from app.schemas.entities import (
    ForecastEstimateRead,
    PricingCandidateRead,
    PricingEligibleBatchRead,
    PricingPolicyRead,
    PricingRecommendationDetailRead,
    PricingRecommendationGenerateRequest,
)
from app.services.forecast_estimates import ForecastEstimate, get_forecast_estimate
from app.services.inventory import ExpiryEvaluation, evaluate_batch_expiry, get_enriched_batches
from app.services.pricing import CandidatePrice, PricingEligibilityError, evaluate_pricing_decision

router = APIRouter(prefix="/api/pricing", tags=["Pricing"])


def _reference_date(reference_date: date | None, settings: Settings) -> date:
    return reference_date or settings.reference_date or date.today()


def _forecast_read(forecast: ForecastEstimate) -> ForecastEstimateRead:
    return ForecastEstimateRead(
        expected_daily_demand=forecast.expected_daily_demand,
        forecast_source=forecast.forecast_source,
        created_at=forecast.created_at,
        available=forecast.available,
        note=forecast.note,
    )


def _candidate_dict(candidate: CandidatePrice) -> dict[str, object]:
    return {
        "candidate_price": str(candidate.candidate_price),
        "discount_percentage": str(candidate.discount_percentage),
        "projected_daily_demand": candidate.projected_daily_demand,
        "projected_sell_through": str(candidate.projected_sell_through),
        "expected_units_sold": candidate.expected_units_sold,
        "expected_unsold_units": candidate.expected_unsold_units,
        "expected_revenue": str(candidate.expected_revenue),
        "expected_product_cost": str(candidate.expected_product_cost),
        "expected_disposal_cost": str(candidate.expected_disposal_cost),
        "expected_net_recovery": str(candidate.expected_net_recovery),
    }


def _candidates_from_json(serialized: str) -> list[PricingCandidateRead]:
    try:
        decoded = json.loads(serialized)
    except json.JSONDecodeError:
        return []
    return [PricingCandidateRead.model_validate(candidate) for candidate in decoded if isinstance(candidate, dict)]


def _recommendation_read(
    recommendation: PricingRecommendation,
    batch: InventoryBatch,
    expiry: ExpiryEvaluation,
) -> PricingRecommendationDetailRead:
    return PricingRecommendationDetailRead(
        id=recommendation.id,
        inventory_batch_id=recommendation.inventory_batch_id,
        batch_code=batch.batch_code,
        product_name=batch.product.name,
        regular_price=recommendation.regular_price,
        recommended_price=recommendation.recommended_price,
        minimum_allowed_price=recommendation.minimum_allowed_price,
        discount_percentage=Decimal(recommendation.discount_basis_points) / Decimal("100"),
        forecast=ForecastEstimateRead(
            expected_daily_demand=recommendation.expected_daily_demand,
            forecast_source=recommendation.forecast_source,
            created_at=recommendation.created_at,
            available=True,
            note=recommendation.forecast_note,
        ),
        expected_units_sold=recommendation.expected_units_sold,
        expected_unsold_units=recommendation.expected_unsold_units,
        expected_revenue=recommendation.expected_revenue,
        expected_net_recovery=recommendation.expected_net_recovery,
        waste_risk=recommendation.waste_risk,
        decision_status=recommendation.decision_status,
        days_to_expiry=expiry.days_to_expiry,
        explanation=recommendation.reason,
        candidates=_candidates_from_json(recommendation.candidates_json),
        created_at=recommendation.created_at,
    )


@router.get("/policy", response_model=PricingPolicyRead)
def pricing_policy(settings: Settings = Depends(get_settings)) -> PricingPolicyRead:
    policy = get_pricing_policy(settings)
    return PricingPolicyRead(
        minimum_margin=policy.minimum_margin,
        maximum_discount=policy.maximum_discount,
        disposal_cost_per_unsold_unit=policy.disposal_cost_per_unsold_unit,
        demand_lift_per_discount_percent=policy.demand_lift_per_discount_percent,
        candidate_discounts=list(policy.candidate_discounts),
        note=(
            "Demand lift is a configurable policy assumption, not a learned price-elasticity claim. "
            "Approval never changes a product price."
        ),
    )


@router.get("/eligible-batches", response_model=list[PricingEligibleBatchRead])
def eligible_batches(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[PricingEligibleBatchRead]:
    effective_date = _reference_date(reference_date, settings)
    result: list[PricingEligibleBatchRead] = []
    for batch, expiry in get_enriched_batches(db, effective_date):
        forecast = get_forecast_estimate(db, batch, effective_date)
        reason: str | None = None
        if not expiry.is_sellable:
            reason = "Expired and sold-out inventory is never eligible for pricing."
        elif not forecast.available:
            reason = forecast.note
        result.append(
            PricingEligibleBatchRead(
                batch=_serialize_batch(batch, expiry, effective_date),
                eligible=reason is None,
                ineligibility_reason=reason,
                forecast=_forecast_read(forecast),
            )
        )
    return result


@router.post("/recommendations/generate", response_model=PricingRecommendationDetailRead, status_code=status.HTTP_201_CREATED)
def generate_recommendation(
    payload: PricingRecommendationGenerateRequest,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PricingRecommendationDetailRead:
    effective_date = _reference_date(reference_date, settings)
    batch = db.scalar(
        select(InventoryBatch)
        .options(joinedload(InventoryBatch.product))
        .where(InventoryBatch.id == payload.batch_id)
    )
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory batch was not found.")
    expiry = evaluate_batch_expiry(batch.expiry_date, batch.quantity_available, effective_date)
    forecast = get_forecast_estimate(db, batch, effective_date)
    try:
        decision = evaluate_pricing_decision(batch, expiry, forecast, get_pricing_policy(settings))
    except PricingEligibilityError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error

    recommendation = PricingRecommendation(
        inventory_batch_id=batch.id,
        recommended_price=decision.selected.candidate_price,
        minimum_allowed_price=decision.minimum_allowed_price,
        regular_price=batch.product.regular_price,
        discount_basis_points=int(decision.selected.discount_percentage * Decimal("100")),
        forecast_source=forecast.forecast_source,
        forecast_note=forecast.note,
        expected_daily_demand=forecast.expected_daily_demand,
        expected_units_sold=decision.selected.expected_units_sold,
        expected_unsold_units=decision.selected.expected_unsold_units,
        expected_revenue=decision.selected.expected_revenue,
        expected_net_recovery=decision.selected.expected_net_recovery,
        waste_risk=decision.waste_risk,
        decision_status=PricingDecisionStatus.DRAFT,
        candidates_json=json.dumps([_candidate_dict(candidate) for candidate in decision.candidates]),
        reason=decision.explanation,
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)
    return _recommendation_read(recommendation, batch, expiry)


@router.get("/recommendations", response_model=list[PricingRecommendationDetailRead])
def list_recommendations(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[PricingRecommendationDetailRead]:
    effective_date = _reference_date(reference_date, settings)
    rows = list(
        db.scalars(
            select(PricingRecommendation)
            .options(joinedload(PricingRecommendation.inventory_batch).joinedload(InventoryBatch.product))
            .order_by(PricingRecommendation.created_at.desc(), PricingRecommendation.id.desc())
        ).all()
    )
    return [
        _recommendation_read(
            row,
            row.inventory_batch,
            evaluate_batch_expiry(row.inventory_batch.expiry_date, row.inventory_batch.quantity_available, effective_date),
        )
        for row in rows
    ]


def _get_recommendation_or_404(db: Session, recommendation_id: int) -> PricingRecommendation:
    row = db.scalar(
        select(PricingRecommendation)
        .options(joinedload(PricingRecommendation.inventory_batch).joinedload(InventoryBatch.product))
        .where(PricingRecommendation.id == recommendation_id)
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pricing recommendation was not found.")
    return row


@router.get("/recommendations/{recommendation_id}", response_model=PricingRecommendationDetailRead)
def get_recommendation(
    recommendation_id: int,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PricingRecommendationDetailRead:
    row = _get_recommendation_or_404(db, recommendation_id)
    effective_date = _reference_date(reference_date, settings)
    expiry = evaluate_batch_expiry(row.inventory_batch.expiry_date, row.inventory_batch.quantity_available, effective_date)
    return _recommendation_read(row, row.inventory_batch, expiry)


def _review_recommendation(
    recommendation_id: int,
    review_status: PricingDecisionStatus,
    reference_date: date | None,
    db: Session,
    settings: Settings,
) -> PricingRecommendationDetailRead:
    row = _get_recommendation_or_404(db, recommendation_id)
    row.decision_status = review_status
    db.commit()
    db.refresh(row)
    effective_date = _reference_date(reference_date, settings)
    expiry = evaluate_batch_expiry(row.inventory_batch.expiry_date, row.inventory_batch.quantity_available, effective_date)
    return _recommendation_read(row, row.inventory_batch, expiry)


@router.post("/recommendations/{recommendation_id}/approve", response_model=PricingRecommendationDetailRead)
def approve_recommendation(
    recommendation_id: int,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PricingRecommendationDetailRead:
    return _review_recommendation(recommendation_id, PricingDecisionStatus.APPROVED, reference_date, db, settings)


@router.post("/recommendations/{recommendation_id}/reject", response_model=PricingRecommendationDetailRead)
def reject_recommendation(
    recommendation_id: int,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PricingRecommendationDetailRead:
    return _review_recommendation(recommendation_id, PricingDecisionStatus.REJECTED, reference_date, db, settings)
