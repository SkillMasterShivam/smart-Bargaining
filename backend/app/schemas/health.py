from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Schema returned by GET /health."""

    status: str
    app_name: str
    version: str
    environment: str
    database: str
    timestamp: datetime
