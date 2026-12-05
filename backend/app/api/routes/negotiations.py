from datetime import date, datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.entities import InventoryBatch, NegotiationOffer, NegotiationSession, PricingRecommendation
from app.models.enums import NegotiationDecision, NegotiationStatus, OfferActor
from app.services.inventory import evaluate_batch_expiry
from app.services.negotiation import MAX_BUYER_ROUNDS, POLICY_VERSION, decide, reserve

router=APIRouter(prefix="/api/negotiations", tags=["Negotiations"])
class SessionCreate(BaseModel): batch_id:int=Field(gt=0); buyer_name:str=Field(min_length=1,max_length=120); requested_quantity:int=Field(gt=0); offered_unit_price:Decimal
class BuyerOffer(BaseModel): offered_unit_price:Decimal
def ref(d:date|None,s:Settings)->date:return d or s.reference_date or date.today()
def out(session:NegotiationSession)->dict:
 return {"id":session.id,"batch_id":session.inventory_batch_id,"buyer_name":session.buyer_name,"requested_quantity":session.requested_quantity,"status":session.status,"locked_regular_price":str(session.locked_regular_price),"locked_target_price":str(session.locked_target_price),"locked_floor_price":str(session.locked_floor_price),"buyer_offer_rounds_used":session.buyer_offer_rounds_used,"maximum_buyer_offer_rounds":session.maximum_buyer_offer_rounds,"agreed_unit_price":str(session.agreed_unit_price) if session.agreed_unit_price is not None else None,"agreed_quantity":session.agreed_quantity,"policy_version":session.policy_version,"offers":[{"actor":o.actor,"decision":o.decision,"price":str(o.offered_price),"quantity":o.offered_quantity,"message":o.message,"reasoning":o.reasoning_summary} for o in session.offers]}
@router.get('/eligible-batches')
def eligible(d:date|None=Query(None,alias='reference_date'),db:Session=Depends(get_db),settings:Settings=Depends(get_settings)):
 r=ref(d,settings); rows=[]
 for b in db.scalars(select(InventoryBatch).options(joinedload(InventoryBatch.product))).all():
  e=evaluate_batch_expiry(b.expiry_date,b.quantity_available,r); rec=db.scalar(select(PricingRecommendation).where(PricingRecommendation.inventory_batch_id==b.id).order_by(PricingRecommendation.id.desc()))
  if e.is_sellable and rec and rec.minimum_allowed_price>0: rows.append({"batch_id":b.id,"product":b.product.name,"batch_code":b.batch_code,"quantity_available":b.quantity_available,"days_to_expiry":e.days_to_expiry,"regular_price":str(b.product.regular_price),"target_price":str(rec.recommended_price),"floor_price":str(rec.minimum_allowed_price),"forecast_source":rec.forecast_source})
 return rows
@router.post('/sessions')
def create(p:SessionCreate,d:date|None=Query(None,alias='reference_date'),db:Session=Depends(get_db),settings:Settings=Depends(get_settings)):
 r=ref(d,settings); b=db.scalar(select(InventoryBatch).options(joinedload(InventoryBatch.product)).where(InventoryBatch.id==p.batch_id)); rec=db.scalar(select(PricingRecommendation).where(PricingRecommendation.inventory_batch_id==p.batch_id).order_by(PricingRecommendation.id.desc()))
 if not b or not rec: raise HTTPException(422,'A valid pricing recommendation is required.')
 if not evaluate_batch_expiry(b.expiry_date,b.quantity_available,r).is_sellable or p.requested_quantity>b.quantity_available: raise HTTPException(422,'Batch is not safely available for the requested quantity.')
 s=NegotiationSession(inventory_batch_id=b.id,buyer_name=p.buyer_name.strip(),requested_quantity=p.requested_quantity,pricing_recommendation_id=rec.id,locked_regular_price=b.product.regular_price,locked_target_price=rec.recommended_price,locked_floor_price=rec.minimum_allowed_price,locked_available_quantity=b.quantity_available,maximum_buyer_offer_rounds=MAX_BUYER_ROUNDS,policy_version=POLICY_VERSION,status=NegotiationStatus.OPEN,buyer_offer_rounds_used=1); db.add(s); db.flush(); db.add(NegotiationOffer(session_id=s.id,round_number=1,offered_price=p.offered_unit_price,offered_quantity=p.requested_quantity,actor=OfferActor.BUYER,decision=NegotiationDecision.OFFER,message='Buyer opening offer.',reasoning_summary='Buyer supplied offer.')); agent=decide(db,s,p.offered_unit_price,r); db.add(agent); db.commit(); db.refresh(s); return out(s)
@router.get('/sessions')
def sessions(db:Session=Depends(get_db)): return [out(x) for x in db.scalars(select(NegotiationSession).options(joinedload(NegotiationSession.offers)).order_by(NegotiationSession.id.desc())).unique().all()]
@router.get('/sessions/{sid}')
def get(sid:int,db:Session=Depends(get_db)): 
 s=db.scalar(select(NegotiationSession).options(joinedload(NegotiationSession.offers)).where(NegotiationSession.id==sid));
 if not s: raise HTTPException(404,'Session not found.');
 return out(s)
@router.post('/sessions/{sid}/buyer-offers')
def offer(sid:int,p:BuyerOffer,d:date|None=Query(None,alias='reference_date'),db:Session=Depends(get_db),settings:Settings=Depends(get_settings)):
 s=db.scalar(select(NegotiationSession).options(joinedload(NegotiationSession.offers)).where(NegotiationSession.id==sid));
 if not s: raise HTTPException(404,'Session not found.')
 if s.status not in (NegotiationStatus.OPEN,NegotiationStatus.COUNTERED): raise HTTPException(422,'This negotiation session is closed.')
 s.buyer_offer_rounds_used+=1; db.add(NegotiationOffer(session_id=s.id,round_number=s.buyer_offer_rounds_used*2-1,offered_price=p.offered_unit_price,offered_quantity=s.requested_quantity,actor=OfferActor.BUYER,decision=NegotiationDecision.OFFER,message='Buyer follow-up offer.',reasoning_summary='Buyer supplied offer.'))
 try: agent=decide(db,s,p.offered_unit_price,ref(d,settings))
 except ValueError as e: db.rollback(); raise HTTPException(422,str(e))
 db.add(agent); db.commit(); db.refresh(s); return out(s)
@router.post('/sessions/{sid}/accept-counteroffer')
def accept(sid:int,d:date|None=Query(None,alias='reference_date'),db:Session=Depends(get_db),settings:Settings=Depends(get_settings)):
 s=db.scalar(select(NegotiationSession).options(joinedload(NegotiationSession.offers)).where(NegotiationSession.id==sid));
 if not s: raise HTTPException(404,'Session not found.')
 if s.status==NegotiationStatus.ACCEPTED: return out(s)
 if s.status not in (NegotiationStatus.OPEN,NegotiationStatus.COUNTERED): raise HTTPException(422,'This negotiation session is closed.')
 counter=next((o for o in reversed(s.offers) if o.actor==OfferActor.SELLER_AGENT and o.decision==NegotiationDecision.COUNTER),None)
 if not counter: raise HTTPException(422,'No active seller counteroffer.')
 try: reserve(db,s,counter.offered_price,ref(d,settings))
 except ValueError as e: db.rollback(); raise HTTPException(409,str(e))
 db.add(NegotiationOffer(session_id=s.id,round_number=max((o.round_number for o in s.offers),default=0)+1,offered_price=counter.offered_price,offered_quantity=s.requested_quantity,actor=OfferActor.BUYER,decision=NegotiationDecision.ACCEPT,message='Buyer accepted the seller counteroffer.',reasoning_summary='Explicit buyer acceptance recorded before inventory reservation.'))
 db.commit(); db.refresh(s); return out(s)
@router.post('/sessions/{sid}/cancel')
def cancel(sid:int,db:Session=Depends(get_db)):
 s=db.get(NegotiationSession,sid)
 if not s: raise HTTPException(404,'Session not found.')
 if s.status in (NegotiationStatus.ACCEPTED,NegotiationStatus.REJECTED,NegotiationStatus.CANCELLED): raise HTTPException(422,'Session is already closed.')
 s.status=NegotiationStatus.CANCELLED;s.closed_at=datetime.now(timezone.utc);db.commit();db.refresh(s);return out(s)
