from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base

settings = get_settings()

connect_args: dict[str, Any] = {}
if settings.database_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    future=True,
)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection: Any, connection_record: Any) -> None:
    """Enable foreign-key enforcement on SQLite connections."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def init_db(target_engine: Engine | None = None) -> None:
    """Import ORM models, create tables, and add backward-compatible SQLite columns."""
    import app.models.entities  # noqa: F401

    active_engine = target_engine or engine
    Base.metadata.create_all(bind=active_engine)
    if active_engine.dialect.name != "sqlite":
        return
    additions = {
        "daily_sales": {"is_synthetic": "BOOLEAN NOT NULL DEFAULT 0"},
        "pricing_recommendations": {
            "regular_price": "INTEGER NOT NULL DEFAULT 0",
            "discount_basis_points": "INTEGER NOT NULL DEFAULT 0",
            "forecast_source": "VARCHAR(32) NOT NULL DEFAULT 'unavailable'",
            "forecast_note": "TEXT NOT NULL DEFAULT ''",
            "expected_daily_demand": "INTEGER NOT NULL DEFAULT 0",
            "expected_unsold_units": "INTEGER NOT NULL DEFAULT 0",
            "expected_revenue": "INTEGER NOT NULL DEFAULT 0",
            "expected_net_recovery": "INTEGER NOT NULL DEFAULT 0",
            "decision_status": "VARCHAR(16) NOT NULL DEFAULT 'draft'",
            "candidates_json": "TEXT NOT NULL DEFAULT '[]'",
        },
        "negotiation_sessions": {
            "pricing_recommendation_id": "INTEGER",
            "locked_regular_price": "INTEGER NOT NULL DEFAULT 0",
            "locked_target_price": "INTEGER NOT NULL DEFAULT 0",
            "locked_floor_price": "INTEGER NOT NULL DEFAULT 0",
            "locked_available_quantity": "INTEGER NOT NULL DEFAULT 0",
            "agreed_unit_price": "INTEGER",
            "agreed_quantity": "INTEGER",
            "buyer_offer_rounds_used": "INTEGER NOT NULL DEFAULT 0",
            "maximum_buyer_offer_rounds": "INTEGER NOT NULL DEFAULT 3",
            "policy_version": "VARCHAR(32) NOT NULL DEFAULT 'negotiation-v1'",
            "updated_at": "DATETIME",
            "closed_at": "DATETIME",
        },
        "negotiation_offers": {
            "decision": "VARCHAR(16) NOT NULL DEFAULT 'offer'",
            "reasoning_summary": "TEXT NOT NULL DEFAULT ''",
        },
    }
    inspector = inspect(active_engine)
    with active_engine.begin() as connection:
        for table_name, columns in additions.items():
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, definition in columns.items():
                if column_name not in existing:
                    connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}"))


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session for FastAPI dependencies."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
