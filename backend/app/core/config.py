from datetime import date
from decimal import Decimal
from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "BargainIQ"
    app_version: str = "0.1.0"
    environment: str = "development"
    database_url: str = "sqlite:///./bargainiq.db"
    reference_date: date | None = None
    pricing_minimum_margin: Decimal = Decimal("0.00")
    pricing_maximum_discount: Decimal = Decimal("40.00")
    pricing_disposal_cost_per_unit: Decimal = Decimal("0.00")
    pricing_demand_lift_per_discount_percent: Decimal = Decimal("0.0125")
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
