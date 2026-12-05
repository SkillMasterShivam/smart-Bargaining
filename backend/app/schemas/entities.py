from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    BatchStatus,
    ComputedInventoryStatus,
    NegotiationStatus,
    OfferActor,
    ForecastSource,
    PricingDecisionStatus,
    WasteRisk,
)

_TWO_PLACES = Decimal("0.01")


def _parse_currency_decimal(value: object) -> Decimal:
    """Parse non-float currency inputs into fixed-point Decimal(0.01)."""
    if isinstance(value, float):
        raise ValueError("Currency values must not use float; pass Decimal, int, or string.")
    if isinstance(value, Decimal):
        return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
    if isinstance(value, (int, str)):
        return Decimal(value).quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
    raise ValueError("Invalid currency value.")


CurrencyAmount = Annotated[
    Decimal,
    BeforeValidator(_parse_currency_decimal),
    Field(ge=Decimal("0.00"), max_digits=12, decimal_places=2),
]


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: str = Field(min_length=1, max_length=80)
    unit: str = Field(min_length=1, max_length=32)
    regular_price: CurrencyAmount
    unit_cost: CurrencyAmount
    active: bool = True

    @field_validator("name", "category", "unit")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped

    @model_validator(mode="after")
    def validate_positive_regular_price(self) -> "ProductBase":
        if self.regular_price <= Decimal("0.00"):
            raise ValueError("regular_price must be greater than zero.")
        return self


class ProductCreate(ProductBase):
    pass


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class InventoryBatchBase(BaseModel):
    product_id: int = Field(gt=0)
    batch_code: str = Field(min_length=1, max_length=64)
    received_date: date
    expiry_date: date
    quantity_received: int = Field(gt=0)
    quantity_available: int = Field(ge=0)
    status: BatchStatus = BatchStatus.ACTIVE

    @field_validator("batch_code")
    @classmethod
    def strip_batch_code(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("batch_code cannot be blank.")
        return stripped

    @model_validator(mode="after")
    def validate_dates_and_quantities(self) -> "InventoryBatchBase":
        if self.expiry_date < self.received_date:
            raise ValueError("expiry_date cannot be earlier than received_date.")
        if self.quantity_available > self.quantity_received:
            raise ValueError("quantity_available cannot exceed quantity_received.")
        return self


class InventoryBatchCreate(InventoryBatchBase):
    pass


class InventoryBatchRead(InventoryBatchBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class InventoryBatchDetailRead(InventoryBatchRead):
    product: ProductRead
    days_to_expiry: int
    computed_status: ComputedInventoryStatus
    is_sellable: bool
    sellability_label: str
    reference_date: date


class BatchQuantityUpdate(BaseModel):
    quantity_available: int

    @field_validator("quantity_available")
    @classmethod
    def validate_non_negative_quantity(cls, value: int) -> int:
        if value < 0:
            raise ValueError("quantity_available cannot be negative.")
        return value


class DashboardSummaryResponse(BaseModel):
    reference_date: date
    total_products: int
    total_batches: int
    total_active_batches: int
    total_near_expiry_units: int
    critical_batches: int
    near_expiry_batches: int
    fresh_batches: int
    sold_out_batches: int
    expired_batches: int
    expired_units: int
    fresh_units: int
    near_expiry_only_units: int
    critical_units: int
    recommended_markdowns: int
    active_negotiations: int
    potential_waste_avoided: Decimal | None
    potential_waste_avoided_note: str
    is_demo_mode: bool


class DailySalesBase(BaseModel):
    product_id: int = Field(gt=0)
    date: date
    units_sold: int = Field(ge=0)
    selling_price: CurrencyAmount
    promotion_flag: bool = False


class DailySalesCreate(DailySalesBase):
    pass


class DailySalesRead(DailySalesBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class PricingRecommendationBase(BaseModel):
    inventory_batch_id: int = Field(gt=0)
    recommended_price: CurrencyAmount
    minimum_allowed_price: CurrencyAmount
    expected_units_sold: int = Field(ge=0)
    waste_risk: WasteRisk
    reason: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_price_floor(self) -> "PricingRecommendationBase":
        if self.recommended_price < self.minimum_allowed_price:
            raise ValueError("recommended_price cannot be below minimum_allowed_price.")
        return self


class PricingRecommendationCreate(PricingRecommendationBase):
    pass


class PricingRecommendationRead(PricingRecommendationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class PricingCandidateRead(BaseModel):
    candidate_price: CurrencyAmount
    discount_percentage: Decimal = Field(ge=Decimal("0"))
    projected_daily_demand: int = Field(ge=0)
    projected_sell_through: Decimal = Field(ge=Decimal("0"))
    expected_units_sold: int = Field(ge=0)
    expected_unsold_units: int = Field(ge=0)
    expected_revenue: CurrencyAmount
    expected_product_cost: CurrencyAmount
    expected_disposal_cost: CurrencyAmount
    expected_net_recovery: CurrencyAmount


class ForecastEstimateRead(BaseModel):
    expected_daily_demand: int | None
    forecast_source: ForecastSource
    created_at: datetime
    available: bool
    note: str


class PricingPolicyRead(BaseModel):
    minimum_margin: Decimal
    maximum_discount: Decimal
    disposal_cost_per_unsold_unit: CurrencyAmount
    demand_lift_per_discount_percent: Decimal
    candidate_discounts: list[Decimal]
    note: str


class PricingEligibleBatchRead(BaseModel):
    batch: InventoryBatchDetailRead
    eligible: bool
    ineligibility_reason: str | None
    forecast: ForecastEstimateRead


class PricingRecommendationGenerateRequest(BaseModel):
    batch_id: int = Field(gt=0)


class PricingRecommendationDetailRead(BaseModel):
    id: int
    inventory_batch_id: int
    batch_code: str
    product_name: str
    regular_price: CurrencyAmount
    recommended_price: CurrencyAmount
    minimum_allowed_price: CurrencyAmount
    discount_percentage: Decimal
    forecast: ForecastEstimateRead
    expected_units_sold: int
    expected_unsold_units: int
    expected_revenue: CurrencyAmount
    expected_net_recovery: CurrencyAmount
    waste_risk: WasteRisk
    decision_status: PricingDecisionStatus
    days_to_expiry: int
    explanation: str
    candidates: list[PricingCandidateRead]
    created_at: datetime


class NegotiationSessionBase(BaseModel):
    inventory_batch_id: int = Field(gt=0)
    buyer_name: str = Field(min_length=1, max_length=120)
    requested_quantity: int = Field(gt=0)
    status: NegotiationStatus = NegotiationStatus.OPEN


class NegotiationSessionCreate(NegotiationSessionBase):
    pass


class NegotiationSessionRead(NegotiationSessionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class NegotiationOfferBase(BaseModel):
    session_id: int = Field(gt=0)
    round_number: int = Field(ge=1)
    offered_price: CurrencyAmount
    offered_quantity: int = Field(gt=0)
    actor: OfferActor
    message: str = Field(min_length=1)


class NegotiationOfferCreate(NegotiationOfferBase):
    pass


class NegotiationOfferRead(NegotiationOfferBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
