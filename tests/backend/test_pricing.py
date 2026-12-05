from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.pricing_policy import PricingPolicy
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.entities import DailySales, InventoryBatch, Product
from app.models.enums import ForecastSource
from app.seed_demo import seed_demo_data
from app.services.forecast_estimates import ForecastEstimate
from app.services.inventory import evaluate_batch_expiry
from app.services.pricing import PricingEligibilityError, evaluate_pricing_decision


REFERENCE_DATE = date(2026, 11, 28)


def _client(tmp_path: Path) -> tuple[TestClient, sessionmaker[Session]]:
    engine = create_engine(f"sqlite:///{tmp_path / 'pricing.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, class_=Session)

    def override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    return TestClient(app), factory


def _policy(disposal: str = "0.00", lift: str = "0.0125") -> PricingPolicy:
    return PricingPolicy(
        minimum_margin=Decimal("0.00"),
        maximum_discount=Decimal("40.00"),
        disposal_cost_per_unsold_unit=Decimal(disposal),
        demand_lift_per_discount_percent=Decimal(lift),
        candidate_discounts=tuple(Decimal(value) for value in range(0, 41, 5)),
    )


def _batch(days_to_expiry: int, available: int = 25) -> InventoryBatch:
    product = Product(
        id=1,
        name="Policy Test Milk",
        category="Dairy",
        unit="carton",
        regular_price=Decimal("5.00"),
        unit_cost=Decimal("2.00"),
        active=True,
    )
    return InventoryBatch(
        id=1,
        product_id=1,
        product=product,
        batch_code="USER-TEST",
        received_date=REFERENCE_DATE,
        expiry_date=date.fromordinal(REFERENCE_DATE.toordinal() + days_to_expiry),
        quantity_received=available,
        quantity_available=available,
    )


def _forecast(demand: int = 10) -> ForecastEstimate:
    return ForecastEstimate(
        expected_daily_demand=demand,
        forecast_source=ForecastSource.HISTORICAL_BASELINE,
        created_at=datetime.now(timezone.utc),
        available=True,
        note="Test baseline",
    )


def test_pricing_is_decimal_safe_deterministic_and_respects_floor() -> None:
    batch = _batch(2)
    expiry = evaluate_batch_expiry(batch.expiry_date, batch.quantity_available, REFERENCE_DATE)
    first = evaluate_pricing_decision(batch, expiry, _forecast(), _policy("0.50"))
    second = evaluate_pricing_decision(batch, expiry, _forecast(), _policy("0.50"))
    assert first.selected == second.selected
    assert first.selected.candidate_price <= batch.product.regular_price
    assert first.selected.candidate_price >= first.minimum_allowed_price
    assert all(isinstance(candidate.expected_net_recovery, Decimal) for candidate in first.candidates)
    assert all(candidate.expected_units_sold <= batch.quantity_available for candidate in first.candidates)


def test_lower_remaining_shelf_life_can_increase_markdown_urgency() -> None:
    fresh = _batch(6)
    critical = _batch(0)
    policy = _policy(disposal="5.00", lift="0.20")
    fresh_decision = evaluate_pricing_decision(
        fresh, evaluate_batch_expiry(fresh.expiry_date, fresh.quantity_available, REFERENCE_DATE), _forecast(), policy
    )
    critical_decision = evaluate_pricing_decision(
        critical, evaluate_batch_expiry(critical.expiry_date, critical.quantity_available, REFERENCE_DATE), _forecast(), policy
    )
    assert critical_decision.selected.discount_percentage >= fresh_decision.selected.discount_percentage


def test_expired_and_sold_out_are_rejected_by_pure_pricing_logic() -> None:
    for days, available in [(-1, 10), (4, 0)]:
        batch = _batch(days, available)
        expiry = evaluate_batch_expiry(batch.expiry_date, batch.quantity_available, REFERENCE_DATE)
        try:
            evaluate_pricing_decision(batch, expiry, _forecast(), _policy())
        except PricingEligibilityError:
            pass
        else:
            raise AssertionError("Unsafe batch must not produce a pricing decision")


def test_api_uses_visible_synthetic_demo_forecast_and_review_never_changes_price(tmp_path: Path) -> None:
    client, factory = _client(tmp_path)
    try:
        with factory() as db:
            seed_demo_data(db, REFERENCE_DATE)
        eligible = client.get(f"/api/pricing/eligible-batches?reference_date={REFERENCE_DATE}")
        assert eligible.status_code == 200
        payload = eligible.json()
        milk = next(row for row in payload if row["batch"]["batch_code"] == "DEMO-MILK-001")
        assert milk["eligible"] is True
        assert milk["forecast"]["forecast_source"] == "synthetic_demo"
        assert "Synthetic demo" in milk["forecast"]["note"]

        generated = client.post(
            f"/api/pricing/recommendations/generate?reference_date={REFERENCE_DATE}",
            json={"batch_id": milk["batch"]["id"]},
        )
        assert generated.status_code == 201
        recommendation = generated.json()
        assert recommendation["forecast"]["forecast_source"] == "synthetic_demo"
        assert recommendation["recommended_price"] <= recommendation["regular_price"]
        assert recommendation["recommended_price"] >= recommendation["minimum_allowed_price"]
        assert recommendation["candidates"]
        assert "does not change" in recommendation["explanation"]

        with factory() as db:
            product_price = db.get(Product, milk["batch"]["product_id"]).regular_price
        approved = client.post(
            f"/api/pricing/recommendations/{recommendation['id']}/approve?reference_date={REFERENCE_DATE}"
        )
        assert approved.status_code == 200
        assert approved.json()["decision_status"] == "approved"
        rejected = client.post(
            f"/api/pricing/recommendations/{recommendation['id']}/reject?reference_date={REFERENCE_DATE}"
        )
        assert rejected.status_code == 200
        assert rejected.json()["decision_status"] == "rejected"
        with factory() as db:
            assert db.get(Product, milk["batch"]["product_id"]).regular_price == product_price
    finally:
        app.dependency_overrides.clear()


def test_api_refuses_expired_sold_out_and_unavailable_forecasts(tmp_path: Path) -> None:
    client, factory = _client(tmp_path)
    try:
        with factory() as db:
            product = Product(name="User cheese", category="Dairy", unit="pack", regular_price=Decimal("4.00"), unit_cost=Decimal("2.00"), active=True)
            db.add(product)
            db.flush()
            unsafe = [
                InventoryBatch(product_id=product.id, batch_code="USER-EXPIRED", received_date=date(2026, 11, 20), expiry_date=date(2026, 11, 27), quantity_received=4, quantity_available=4),
                InventoryBatch(product_id=product.id, batch_code="USER-SOLD", received_date=date(2026, 11, 20), expiry_date=date(2026, 12, 5), quantity_received=4, quantity_available=0),
                InventoryBatch(product_id=product.id, batch_code="USER-NO-FORECAST", received_date=date(2026, 11, 20), expiry_date=date(2026, 12, 5), quantity_received=4, quantity_available=4),
            ]
            db.add_all(unsafe)
            db.commit()
            ids = [batch.id for batch in unsafe]
        for batch_id in ids:
            response = client.post(
                f"/api/pricing/recommendations/generate?reference_date={REFERENCE_DATE}", json={"batch_id": batch_id}
            )
            assert response.status_code == 422
        assert client.get(f"/api/pricing/recommendations?reference_date={REFERENCE_DATE}").json() == []
    finally:
        app.dependency_overrides.clear()
