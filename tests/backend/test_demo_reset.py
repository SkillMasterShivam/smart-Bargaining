from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.models.entities import InventoryBatch, Product
from app.reset_demo import preview_demo_reset, reset_demo_batches
from app.seed_demo import seed_demo_data


def test_demo_reset_is_scoped_to_tagged_batches_in_temporary_database() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, class_=Session)
    with factory() as db:
        seed_demo_data(db, date(2026, 11, 28))
        user_product = Product(name="User product", category="Test", unit="each", regular_price=Decimal("5.00"), unit_cost=Decimal("2.00"), active=True)
        db.add(user_product)
        db.flush()
        user_batch = InventoryBatch(product_id=user_product.id, batch_code="USER-KEEP-001", received_date=date(2026, 11, 28), expiry_date=date(2026, 12, 5), quantity_received=3, quantity_available=3)
        db.add(user_batch)
        db.commit()

        preview = preview_demo_reset(db)
        assert preview.batches == 9
        assert "USER-KEEP-001" not in preview.batch_codes

        applied = reset_demo_batches(db)
        assert applied == preview
        assert db.scalar(select(InventoryBatch).where(InventoryBatch.batch_code == "USER-KEEP-001")) is not None
        assert list(db.scalars(select(InventoryBatch).where(InventoryBatch.batch_code.like("DEMO-%")))) == []
