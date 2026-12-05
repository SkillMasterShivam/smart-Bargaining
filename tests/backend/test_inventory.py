from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.entities import InventoryBatch, Product
from app.models.enums import ComputedInventoryStatus
from app.seed_demo import seed_demo_data
from app.services.inventory import evaluate_batch_expiry


def _make_isolated_client(tmp_path: Path) -> tuple[TestClient, sessionmaker[Session]]:
    db_file = tmp_path / "inventory_api.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        class_=Session,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSessionLocal


def test_expiry_status_rules_single_source_of_truth() -> None:
    ref = date(2026, 11, 28)

    sold_out = evaluate_batch_expiry(date(2026, 12, 5), 0, ref)
    assert sold_out.computed_status == ComputedInventoryStatus.SOLD_OUT
    assert sold_out.is_sellable is False
    assert sold_out.sellability_label == "Not sellable"

    expired = evaluate_batch_expiry(date(2026, 11, 27), 10, ref)
    assert expired.days_to_expiry == -1
    assert expired.computed_status == ComputedInventoryStatus.EXPIRED
    assert expired.is_sellable is False
    assert expired.sellability_label == "Not sellable"

    critical_today = evaluate_batch_expiry(date(2026, 11, 28), 5, ref)
    assert critical_today.days_to_expiry == 0
    assert critical_today.computed_status == ComputedInventoryStatus.CRITICAL
    assert critical_today.is_sellable is True

    critical_tomorrow = evaluate_batch_expiry(date(2026, 11, 29), 5, ref)
    assert critical_tomorrow.days_to_expiry == 1
    assert critical_tomorrow.computed_status == ComputedInventoryStatus.CRITICAL
    assert critical_tomorrow.is_sellable is True

    near_two = evaluate_batch_expiry(date(2026, 11, 30), 5, ref)
    assert near_two.days_to_expiry == 2
    assert near_two.computed_status == ComputedInventoryStatus.NEAR_EXPIRY
    assert near_two.is_sellable is True

    near_three = evaluate_batch_expiry(date(2026, 12, 1), 5, ref)
    assert near_three.days_to_expiry == 3
    assert near_three.computed_status == ComputedInventoryStatus.NEAR_EXPIRY
    assert near_three.is_sellable is True

    fresh = evaluate_batch_expiry(date(2026, 12, 2), 5, ref)
    assert fresh.days_to_expiry == 4
    assert fresh.computed_status == ComputedInventoryStatus.FRESH
    assert fresh.is_sellable is True


def test_products_and_batch_validation_rules(tmp_path: Path) -> None:
    client, _ = _make_isolated_client(tmp_path)
    try:
        # Reject zero regular_price
        bad_product = client.post(
            "/api/products",
            json={
                "name": "Invalid Price Item",
                "category": "Dairy",
                "unit": "pack",
                "regular_price": "0.00",
                "unit_cost": "1.00",
                "active": True,
            },
        )
        assert bad_product.status_code == 422

        # Create valid product using Decimal string inputs
        prod_resp = client.post(
            "/api/products",
            json={
                "name": "Fresh Oats Milk 1L",
                "category": "Dairy",
                "unit": "carton",
                "regular_price": "4.25",
                "unit_cost": "2.10",
                "active": True,
            },
        )
        assert prod_resp.status_code == 201
        product = prod_resp.json()
        assert product["regular_price"] == "4.25"

        # Reject expiry_date earlier than received_date
        bad_dates = client.post(
            "/api/inventory/batches?reference_date=2026-11-28",
            json={
                "product_id": product["id"],
                "batch_code": "OAT-BAD-DATES",
                "received_date": "2026-11-28",
                "expiry_date": "2026-11-27",
                "quantity_received": 20,
                "quantity_available": 20,
            },
        )
        assert bad_dates.status_code == 422

        # Reject already-expired batch at creation time
        already_expired = client.post(
            "/api/inventory/batches?reference_date=2026-11-28",
            json={
                "product_id": product["id"],
                "batch_code": "OAT-EXPIRED",
                "received_date": "2026-11-20",
                "expiry_date": "2026-11-26",
                "quantity_received": 20,
                "quantity_available": 15,
            },
        )
        assert already_expired.status_code == 422
        assert "already be expired" in already_expired.json()["detail"]

        # Reject quantity_available > quantity_received
        over_qty = client.post(
            "/api/inventory/batches?reference_date=2026-11-28",
            json={
                "product_id": product["id"],
                "batch_code": "OAT-OVER-QTY",
                "received_date": "2026-11-28",
                "expiry_date": "2026-12-03",
                "quantity_received": 10,
                "quantity_available": 12,
            },
        )
        assert over_qty.status_code == 422

        # Create valid batch
        created = client.post(
            "/api/inventory/batches?reference_date=2026-11-28",
            json={
                "product_id": product["id"],
                "batch_code": "OAT-001",
                "received_date": "2026-11-27",
                "expiry_date": "2026-11-30",
                "quantity_received": 25,
                "quantity_available": 18,
            },
        )
        assert created.status_code == 201
        batch = created.json()
        assert batch["computed_status"] == "NEAR_EXPIRY"
        assert batch["days_to_expiry"] == 2
        assert batch["is_sellable"] is True
        assert batch["sellability_label"] == "Sellable"

        # Prevent negative stock adjustment
        neg_adj = client.patch(
            f"/api/inventory/batches/{batch['id']}/quantity?reference_date=2026-11-28",
            json={"quantity_available": -1},
        )
        assert neg_adj.status_code == 422

        # Prevent exceeding quantity_received
        over_adj = client.patch(
            f"/api/inventory/batches/{batch['id']}/quantity?reference_date=2026-11-28",
            json={"quantity_available": 30},
        )
        assert over_adj.status_code == 422

        # Adjust stock to 0 -> becomes SOLD_OUT and not sellable
        zero_adj = client.patch(
            f"/api/inventory/batches/{batch['id']}/quantity?reference_date=2026-11-28",
            json={"quantity_available": 0},
        )
        assert zero_adj.status_code == 200
        assert zero_adj.json()["computed_status"] == "SOLD_OUT"
        assert zero_adj.json()["is_sellable"] is False
    finally:
        app.dependency_overrides.clear()


def test_seed_demo_filters_sorting_and_dashboard_summary(tmp_path: Path) -> None:
    client, SessionMaker = _make_isolated_client(tmp_path)
    ref_date = date(2026, 11, 28)

    try:
        with SessionMaker() as db:
            # Add a user-created product/batch to ensure seed_demo never erases user data
            user_prod = Product(
                name="Custom Store Honey 300g",
                category="Pantry",
                unit="jar",
                regular_price=Decimal("7.50"),
                unit_cost=Decimal("4.00"),
                active=True,
            )
            db.add(user_prod)
            db.flush()
            user_batch = InventoryBatch(
                product_id=user_prod.id,
                batch_code="USER-HONEY-1",
                received_date=date(2026, 11, 20),
                expiry_date=date(2026, 12, 20),
                quantity_received=12,
                quantity_available=10,
            )
            db.add(user_batch)
            db.commit()

            first = seed_demo_data(db, ref_date)
            assert first["products_created"] >= 6
            assert first["batches_created"] >= 8

            # Idempotent re-run creates 0 duplicates
            second = seed_demo_data(db, ref_date)
            assert second["products_created"] == 0
            assert second["batches_created"] == 0

            # --reset-demo preserves user-created batch
            seed_demo_data(db, ref_date, reset_demo=True)
            preserved = db.scalar(
                select(InventoryBatch).where(InventoryBatch.batch_code == "USER-HONEY-1")
            )
            assert preserved is not None

        # Verify expired items are returned as Not sellable
        expired_resp = client.get(
            "/api/inventory/batches?status=EXPIRED&reference_date=2026-11-28"
        )
        assert expired_resp.status_code == 200
        expired_items = expired_resp.json()
        assert len(expired_items) == 2
        for item in expired_items:
            assert item["computed_status"] == "EXPIRED"
            assert item["is_sellable"] is False
            assert item["sellability_label"] == "Not sellable"
            assert item["days_to_expiry"] < 0

        # Verify search & sorting
        search_resp = client.get(
            "/api/inventory/batches?search=Yogurt&sort_by=quantity_available&sort_order=desc&reference_date=2026-11-28"
        )
        assert search_resp.status_code == 200
        yogurt_items = search_resp.json()
        assert len(yogurt_items) == 2
        assert yogurt_items[0]["quantity_available"] >= yogurt_items[1]["quantity_available"]

        # Verify dashboard summary derived from DB
        summary_resp = client.get("/api/dashboard/summary?reference_date=2026-11-28")
        assert summary_resp.status_code == 200
        summary = summary_resp.json()
        # CRITICAL (24 + 14) + NEAR_EXPIRY (18 + 22) = 78 sellable near-expiry units
        assert summary["total_near_expiry_units"] == 78
        # EXPIRED (6 + 9) = 15 expired units (excluded from near-expiry sellable)
        assert summary["expired_units"] == 15
        assert summary["critical_batches"] == 2
        assert summary["recommended_markdowns"] == 0
        assert summary["active_negotiations"] == 0
        assert summary["potential_waste_avoided"] is None
        assert summary["is_demo_mode"] is True
    finally:
        app.dependency_overrides.clear()
