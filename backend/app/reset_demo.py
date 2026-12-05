"""Safe, dry-run-first removal of explicitly tagged BargainIQ demo batches.

This utility never selects products by name and never removes user-created
inventory. It only targets batch codes beginning with the documented DEMO-
prefix. Related recommendations and negotiation records are removed only
because they are database children of one of those tagged batches.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, init_db
from app.models.entities import InventoryBatch, NegotiationOffer, NegotiationSession, PricingRecommendation
from app.services.inventory import DEMO_BATCH_PREFIX


@dataclass(frozen=True)
class DemoResetPreview:
    batch_codes: list[str]
    batches: int
    pricing_recommendations: int
    negotiation_sessions: int
    negotiation_offers: int


def preview_demo_reset(db: Session) -> DemoResetPreview:
    """Describe only records that would be deleted by a demo reset."""
    batches = list(db.scalars(select(InventoryBatch).where(InventoryBatch.batch_code.like(f"{DEMO_BATCH_PREFIX}%"))).all())
    batch_ids = [batch.id for batch in batches]
    if not batch_ids:
        return DemoResetPreview([], 0, 0, 0, 0)
    recommendation_count = db.scalar(select(func.count()).select_from(PricingRecommendation).where(PricingRecommendation.inventory_batch_id.in_(batch_ids))) or 0
    session_ids = list(db.scalars(select(NegotiationSession.id).where(NegotiationSession.inventory_batch_id.in_(batch_ids))).all())
    offer_count = db.scalar(select(func.count()).select_from(NegotiationOffer).where(NegotiationOffer.session_id.in_(session_ids))) if session_ids else 0
    return DemoResetPreview(
        batch_codes=sorted(batch.batch_code for batch in batches),
        batches=len(batches),
        pricing_recommendations=int(recommendation_count),
        negotiation_sessions=len(session_ids),
        negotiation_offers=int(offer_count or 0),
    )


def reset_demo_batches(db: Session) -> DemoResetPreview:
    """Delete only DEMO-* batches after the caller has explicitly confirmed."""
    preview = preview_demo_reset(db)
    if not preview.batches:
        return preview
    for batch in db.scalars(select(InventoryBatch).where(InventoryBatch.batch_code.like(f"{DEMO_BATCH_PREFIX}%"))).all():
        db.delete(batch)
    db.commit()
    return preview


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry-run or reset explicitly tagged BargainIQ demo batches.")
    parser.add_argument("--confirm-demo-reset", action="store_true", help="Actually delete only DEMO-* batches and their dependent records.")
    args = parser.parse_args()
    init_db()
    with SessionLocal() as db:
        preview = preview_demo_reset(db)
        print(f"[BargainIQ Demo Reset] dry_run={not args.confirm_demo_reset} affected={asdict(preview)}")
        if not args.confirm_demo_reset:
            print("No data changed. Re-run with --confirm-demo-reset to remove only the listed DEMO-* batches.")
            return
        reset_demo_batches(db)
        print("Deleted only the listed DEMO-* batches and their dependent recommendations/negotiations. Products and non-demo records were not deleted.")


if __name__ == "__main__":
    main()
