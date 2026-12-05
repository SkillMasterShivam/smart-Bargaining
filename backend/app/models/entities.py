from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import CurrencyDecimal
from app.models.enums import (
    BatchStatus,
    ForecastSource,
    NegotiationStatus,
    NegotiationDecision,
    OfferActor,
    PricingDecisionStatus,
    WasteRisk,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Product(Base):
    """Master retail product catalog entry."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("regular_price >= 0", name="ck_products_regular_price_non_neg"),
        CheckConstraint("unit_cost >= 0", name="ck_products_unit_cost_non_neg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    regular_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    inventory_batches: Mapped[list["InventoryBatch"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )
    daily_sales: Mapped[list["DailySales"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )


class InventoryBatch(Base):
    """Lot-level inventory batch with explicit expiry tracking."""

    __tablename__ = "inventory_batches"
    __table_args__ = (
        CheckConstraint("quantity_received > 0", name="ck_batches_qty_received_pos"),
        CheckConstraint("quantity_available >= 0", name="ck_batches_qty_available_non_neg"),
        CheckConstraint(
            "quantity_available <= quantity_received",
            name="ck_batches_qty_available_lte_received",
        ),
        CheckConstraint("expiry_date >= received_date", name="ck_batches_expiry_after_received"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    batch_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    received_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    quantity_received: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[BatchStatus] = mapped_column(
        SqlEnum(BatchStatus, native_enum=False),
        default=BatchStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    product: Mapped["Product"] = relationship(back_populates="inventory_batches")
    pricing_recommendations: Mapped[list["PricingRecommendation"]] = relationship(
        back_populates="inventory_batch",
        cascade="all, delete-orphan",
    )
    negotiation_sessions: Mapped[list["NegotiationSession"]] = relationship(
        back_populates="inventory_batch",
        cascade="all, delete-orphan",
    )


class DailySales(Base):
    """Historical daily product demand and realized selling price."""

    __tablename__ = "daily_sales"
    __table_args__ = (
        CheckConstraint("units_sold >= 0", name="ck_daily_sales_units_non_neg"),
        CheckConstraint("selling_price >= 0", name="ck_daily_sales_price_non_neg"),
        UniqueConstraint("product_id", "date", name="uq_daily_sales_product_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    promotion_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    product: Mapped["Product"] = relationship(back_populates="daily_sales")


class PricingRecommendation(Base):
    """Explainable dynamic markdown recommendation for an inventory batch."""

    __tablename__ = "pricing_recommendations"
    __table_args__ = (
        CheckConstraint("recommended_price >= 0", name="ck_pricing_rec_price_non_neg"),
        CheckConstraint("minimum_allowed_price >= 0", name="ck_pricing_min_price_non_neg"),
        CheckConstraint("recommended_price >= minimum_allowed_price", name="ck_pricing_above_floor"),
        CheckConstraint("expected_units_sold >= 0", name="ck_pricing_expected_units_non_neg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inventory_batch_id: Mapped[int] = mapped_column(
        ForeignKey("inventory_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recommended_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    minimum_allowed_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    regular_price: Mapped[Decimal] = mapped_column(
        CurrencyDecimal(), default=Decimal("0.00"), nullable=False
    )
    discount_basis_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    forecast_source: Mapped[ForecastSource] = mapped_column(
        SqlEnum(ForecastSource, native_enum=False), default=ForecastSource.UNAVAILABLE, nullable=False
    )
    forecast_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_daily_demand: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expected_units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_unsold_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expected_revenue: Mapped[Decimal] = mapped_column(
        CurrencyDecimal(), default=Decimal("0.00"), nullable=False
    )
    expected_net_recovery: Mapped[Decimal] = mapped_column(
        CurrencyDecimal(), default=Decimal("0.00"), nullable=False
    )
    waste_risk: Mapped[WasteRisk] = mapped_column(
        SqlEnum(WasteRisk, native_enum=False),
        nullable=False,
    )
    decision_status: Mapped[PricingDecisionStatus] = mapped_column(
        SqlEnum(PricingDecisionStatus, native_enum=False),
        default=PricingDecisionStatus.DRAFT,
        nullable=False,
    )
    candidates_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        server_default=func.now(),
        nullable=False,
    )

    inventory_batch: Mapped["InventoryBatch"] = relationship(
        back_populates="pricing_recommendations"
    )


class NegotiationSession(Base):
    """Bulk buyer negotiation thread linked to a single inventory batch."""

    __tablename__ = "negotiation_sessions"
    __table_args__ = (
        CheckConstraint("requested_quantity > 0", name="ck_neg_session_qty_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inventory_batch_id: Mapped[int] = mapped_column(
        ForeignKey("inventory_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    buyer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    requested_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    pricing_recommendation_id: Mapped[int | None] = mapped_column(ForeignKey("pricing_recommendations.id"), nullable=True)
    locked_regular_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), default=Decimal("0.00"), nullable=False)
    locked_target_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), default=Decimal("0.00"), nullable=False)
    locked_floor_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), default=Decimal("0.00"), nullable=False)
    locked_available_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    agreed_unit_price: Mapped[Decimal | None] = mapped_column(CurrencyDecimal(), nullable=True)
    agreed_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    buyer_offer_rounds_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    maximum_buyer_offer_rounds: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), default="negotiation-v1", nullable=False)
    status: Mapped[NegotiationStatus] = mapped_column(
        SqlEnum(NegotiationStatus, native_enum=False),
        default=NegotiationStatus.OPEN,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    inventory_batch: Mapped["InventoryBatch"] = relationship(
        back_populates="negotiation_sessions"
    )
    offers: Mapped[list["NegotiationOffer"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="NegotiationOffer.round_number",
    )


class NegotiationOffer(Base):
    """Individual round offer or counteroffer within a negotiation session."""

    __tablename__ = "negotiation_offers"
    __table_args__ = (
        CheckConstraint("round_number >= 1", name="ck_neg_offer_round_pos"),
        CheckConstraint("offered_price >= 0", name="ck_neg_offer_price_non_neg"),
        CheckConstraint("offered_quantity > 0", name="ck_neg_offer_qty_pos"),
        UniqueConstraint("session_id", "round_number", name="uq_neg_offer_session_round"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("negotiation_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    offered_price: Mapped[Decimal] = mapped_column(CurrencyDecimal(), nullable=False)
    offered_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    actor: Mapped[OfferActor] = mapped_column(
        SqlEnum(OfferActor, native_enum=False),
        nullable=False,
    )
    decision: Mapped[NegotiationDecision] = mapped_column(
        SqlEnum(NegotiationDecision, native_enum=False), default=NegotiationDecision.OFFER, nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        server_default=func.now(),
        nullable=False,
    )

    session: Mapped["NegotiationSession"] = relationship(back_populates="offers")
