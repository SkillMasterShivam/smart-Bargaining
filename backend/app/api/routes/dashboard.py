from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.entities import DashboardSummaryResponse
from app.services.inventory import compute_dashboard_summary

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    summary="Get database-derived inventory summary for the dashboard",
)
def get_dashboard_summary(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DashboardSummaryResponse:
    """Return live inventory summary counts and honest pending states for future engines."""
    effective_date = reference_date or settings.reference_date or date.today()
    summary = compute_dashboard_summary(db, effective_date)
    return DashboardSummaryResponse(**summary)
