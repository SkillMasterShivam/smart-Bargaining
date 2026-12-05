from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import init_db
from app.models import (
    BatchStatus,
    DailySales,
    InventoryBatch,
    NegotiationOffer,
    NegotiationSession,
    NegotiationStatus,
    OfferActor,
    PricingRecommendation,
    Product,
    WasteRisk,
)


def test_database_tables_and_decimal_models_initialize(tmp_path: Path) -> None:
    db_file = tmp_path / "test_models.db"
    test_engine = create_engine(f"sqlite:///{db_file}", future=True)

    init_db(target_engine=test_engine)
    inspector = inspect(test_engine)
    expected_tables = {
        "products",
        "inventory_batches",
        "daily_sales",
        "pricing_recommendations",
        "negotiation_sessions",
        "negotiation_offers",
    }
    assert expected_tables.issubset(set(inspector.get_table_names()))

    with Session(test_engine) as session:
        product = Product(
            name="Organic Whole Milk 1L",
            category="Dairy",
            unit="carton",
            regular_price=Decimal("4.50"),
            unit_cost=Decimal("2.75"),
            active=True,
        )
        session.add(product)
        session.flush()

        batch = InventoryBatch(
            product_id=product.id,
            batch_code="MILK-20261128-A",
            received_date=date(2026, 11, 20),
            expiry_date=date(2026, 12, 2),
            quantity_received=40,
            quantity_available=28,
            status=BatchStatus.NEAR_EXPIRY,
        )
        session.add(batch)
        session.flush()

        sale = DailySales(
            product_id=product.id,
            date=date(2026, 11, 27),
            units_sold=12,
            selling_price=Decimal("4.50"),
            promotion_flag=False,
        )
        recommendation = PricingRecommendation(
            inventory_batch_id=batch.id,
            recommended_price=Decimal("3.20"),
            minimum_allowed_price=Decimal("2.90"),
            expected_units_sold=22,
            waste_risk=WasteRisk.HIGH,
            reason="4 days to expiry with 28 units remaining.",
        )
        neg_session = NegotiationSession(
            inventory_batch_id=batch.id,
            buyer_name="FreshMart Cafe",
            requested_quantity=15,
            status=NegotiationStatus.OPEN,
        )
        session.add_all([sale, recommendation, neg_session])
        session.flush()

        offer = NegotiationOffer(
            session_id=neg_session.id,
            round_number=1,
            offered_price=Decimal("3.00"),
            offered_quantity=15,
            actor=OfferActor.BUYER,
            message="Bulk pickup today at 3.00 per carton.",
        )
        session.add(offer)
        session.commit()

        saved_product = session.get(Product, product.id)
        assert saved_product is not None
        assert isinstance(saved_product.regular_price, Decimal)
        assert saved_product.regular_price == Decimal("4.50")
        assert saved_product.unit_cost == Decimal("2.75")
        assert len(saved_product.inventory_batches) == 1
        assert len(saved_product.inventory_batches[0].negotiation_sessions[0].offers) == 1


def test_currency_decimal_rejects_float(tmp_path: Path) -> None:
    db_file = tmp_path / "test_float_reject.db"
    test_engine = create_engine(f"sqlite:///{db_file}", future=True)
    Base.metadata.create_all(bind=test_engine)

    with Session(test_engine) as session:
        product = Product(
            name="Sourdough Loaf",
            category="Bakery",
            unit="loaf",
            regular_price=3.99,  # type: ignore[arg-type]
            unit_cost=Decimal("1.50"),
            active=True,
        )
        session.add(product)
        with pytest.raises(Exception, match="must not use float"):
            session.flush()
