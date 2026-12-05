"""Deterministic, floor-protected negotiation policy and reservation operations."""
from __future__ import annotations
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import InventoryBatch, NegotiationOffer, NegotiationSession
from app.models.enums import NegotiationDecision, NegotiationStatus, OfferActor
from app.services.inventory import evaluate_batch_expiry

POLICY_VERSION = "negotiation-v1"
MAX_BUYER_ROUNDS = 3

def money(value: Decimal) -> Decimal: return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def concession(session: NegotiationSession, days: int) -> Decimal:
    urgency = Decimal("0.75") if days <= 1 else Decimal("0.50") if days <= 3 else Decimal("0.20")
    quantity = Decimal(session.requested_quantity) / Decimal(max(1, session.locked_available_quantity))
    round_factor = Decimal(max(0, session.buyer_offer_rounds_used - 1)) * Decimal("0.10")
    return min(Decimal("1"), urgency * Decimal("0.5") + quantity * Decimal("0.3") + round_factor)

def threshold(session: NegotiationSession, days: int) -> Decimal:
    return money(session.locked_target_price - (session.locked_target_price - session.locked_floor_price) * concession(session, days))

def counter_price(session: NegotiationSession, days: int) -> Decimal:
    return max(session.locked_floor_price, threshold(session, days))

def reserve(db: Session, session: NegotiationSession, price: Decimal, reference_date) -> None:
    if session.status == NegotiationStatus.ACCEPTED: return
    batch = db.scalar(select(InventoryBatch).where(InventoryBatch.id == session.inventory_batch_id).with_for_update())
    if batch is None or not evaluate_batch_expiry(batch.expiry_date, batch.quantity_available, reference_date).is_sellable:
        raise ValueError("Batch is no longer sellable; no inventory was reserved.")
    if batch.quantity_available < session.requested_quantity:
        raise ValueError("Insufficient remaining inventory; no inventory was reserved.")
    batch.quantity_available -= session.requested_quantity
    session.agreed_unit_price = min(price, session.locked_target_price, session.locked_regular_price)
    session.agreed_quantity = session.requested_quantity
    session.status = NegotiationStatus.ACCEPTED
    session.closed_at = datetime.now(timezone.utc)

def decide(db: Session, session: NegotiationSession, price: Decimal, reference_date) -> NegotiationOffer:
    batch = db.get(InventoryBatch, session.inventory_batch_id)
    if session.status not in (NegotiationStatus.OPEN, NegotiationStatus.COUNTERED): raise ValueError("This negotiation session is closed.")
    if not batch or not evaluate_batch_expiry(batch.expiry_date, batch.quantity_available, reference_date).is_sellable:
        session.status = NegotiationStatus.EXPIRED; session.closed_at = datetime.now(timezone.utc); raise ValueError("Batch is no longer sellable.")
    if session.requested_quantity > batch.quantity_available: raise ValueError("Requested quantity exceeds current available inventory.")
    if price < session.locked_floor_price:
        session.status = NegotiationStatus.REJECTED; session.closed_at = datetime.now(timezone.utc)
        return NegotiationOffer(session_id=session.id, round_number=session.buyer_offer_rounds_used * 2, offered_price=price, offered_quantity=session.requested_quantity, actor=OfferActor.SELLER_AGENT, decision=NegotiationDecision.REJECT, message=f"Your offer is below our minimum viable price. The lowest available price is {session.locked_floor_price}.", reasoning_summary="Locked floor protection.")
    if price >= threshold(session, (batch.expiry_date-reference_date).days):
        accepted = min(price, session.locked_target_price, session.locked_regular_price); reserve(db, session, accepted, reference_date)
        return NegotiationOffer(session_id=session.id, round_number=session.buyer_offer_rounds_used * 2, offered_price=accepted, offered_quantity=session.requested_quantity, actor=OfferActor.SELLER_AGENT, decision=NegotiationDecision.ACCEPT, message=f"Accepted as an inventory reservation at {accepted} per unit. No payment or contract is created.", reasoning_summary="Offer met policy acceptance threshold.")
    if session.buyer_offer_rounds_used >= session.maximum_buyer_offer_rounds:
        session.status = NegotiationStatus.REJECTED; session.closed_at = datetime.now(timezone.utc)
        return NegotiationOffer(session_id=session.id, round_number=session.buyer_offer_rounds_used * 2, offered_price=price, offered_quantity=session.requested_quantity, actor=OfferActor.SELLER_AGENT, decision=NegotiationDecision.REJECT, message="Maximum buyer-offer rounds reached; no inventory was reserved.", reasoning_summary="Round limit reached.")
    counter = counter_price(session, (batch.expiry_date-reference_date).days); session.status = NegotiationStatus.COUNTERED
    return NegotiationOffer(session_id=session.id, round_number=session.buyer_offer_rounds_used * 2, offered_price=counter, offered_quantity=session.requested_quantity, actor=OfferActor.SELLER_AGENT, decision=NegotiationDecision.COUNTER, message=f"Considering shelf life and requested quantity, I can offer {counter} per unit for {session.requested_quantity} units.", reasoning_summary="Deterministic urgency, quantity, and round concession.")
