from enum import Enum


class BatchStatus(str, Enum):
    """Persisted lifecycle states for a tracked inventory batch."""

    ACTIVE = "active"
    NEAR_EXPIRY = "near_expiry"
    DEPLETED = "depleted"
    EXPIRED = "expired"
    WRITTEN_OFF = "written_off"


class ComputedInventoryStatus(str, Enum):
    """Authoritative computed expiry status derived from a reference date."""

    FRESH = "FRESH"
    NEAR_EXPIRY = "NEAR_EXPIRY"
    CRITICAL = "CRITICAL"
    EXPIRED = "EXPIRED"
    SOLD_OUT = "SOLD_OUT"


class WasteRisk(str, Enum):
    """Estimated spoilage risk classification for a batch recommendation."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PricingDecisionStatus(str, Enum):
    """Manager review state; approval never publishes a real retail price."""

    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"


class ForecastSource(str, Enum):
    """Truthful provenance for a demand input used by pricing."""

    MODEL = "model"
    HISTORICAL_BASELINE = "historical_baseline"
    SYNTHETIC_DEMO = "synthetic_demo"
    UNAVAILABLE = "unavailable"


class NegotiationStatus(str, Enum):
    """Lifecycle states for a bulk buyer negotiation session."""

    OPEN = "open"
    COUNTERED = "countered"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class OfferActor(str, Enum):
    """Participant who submitted a negotiation offer."""

    BUYER = "buyer"
    SYSTEM = "system"
    MANAGER = "manager"
    SELLER_AGENT = "seller_agent"


class NegotiationDecision(str, Enum):
    OFFER = "offer"
    COUNTER = "counter"
    ACCEPT = "accept"
    REJECT = "reject"
