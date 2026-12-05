"""Read-only analytics; operational data and ML evaluation remain explicitly separate."""
from __future__ import annotations
import json
from decimal import Decimal
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.entities import InventoryBatch, NegotiationSession, PricingRecommendation
from app.models.enums import NegotiationStatus, PricingDecisionStatus
from app.services.inventory import evaluate_batch_expiry
from datetime import date

router=APIRouter(prefix='/api/analytics',tags=['Analytics'])
ROOT=Path(__file__).resolve().parents[4]
@router.get('/overview')
def overview(db:Session=Depends(get_db)):
 batches=list(db.scalars(select(InventoryBatch)).all()); recs=list(db.scalars(select(PricingRecommendation)).all()); sessions=list(db.scalars(select(NegotiationSession)).all()); today=date.today()
 reserved=sum(x.agreed_quantity or 0 for x in sessions if x.status==NegotiationStatus.ACCEPTED)
 near=sum(x.quantity_available for x in batches if evaluate_batch_expiry(x.expiry_date,x.quantity_available,today).computed_status.value in ('NEAR_EXPIRY','CRITICAL'))
 expired=sum(x.quantity_available for x in batches if evaluate_batch_expiry(x.expiry_date,x.quantity_available,today).computed_status.value=='EXPIRED')
 return {'active_inventory_batches':sum(1 for x in batches if x.quantity_available>0),'near_expiry_units':near,'expired_units':expired,'total_generated_pricing_recommendations':len(recs),'approved_pricing_recommendations':sum(x.decision_status==PricingDecisionStatus.APPROVED for x in recs),'negotiation_sessions_by_status':{s.value:sum(x.status.value==s.value for x in sessions) for s in NegotiationStatus},'accepted_negotiation_reservations':sum(x.status==NegotiationStatus.ACCEPTED for x in sessions),'reserved_inventory_quantity':reserved,'note':'Operational demo analytics are estimates and reservations, not completed sales.'}
@router.get('/pricing-comparison')
def pricing_comparison(batch_id:int,db:Session=Depends(get_db)):
 rec=db.scalar(select(PricingRecommendation).where(PricingRecommendation.inventory_batch_id==batch_id).order_by(PricingRecommendation.id.desc()))
 if not rec: raise HTTPException(404,'No pricing recommendation for batch.')
 batch=db.get(InventoryBatch,batch_id)
 if not batch: raise HTTPException(404,'Inventory batch not found.')
 candidates=json.loads(rec.candidates_json); by_discount={str(Decimal(str(x['discount_percentage'])).normalize()):x for x in candidates}
 def scenario(name:str, discount:str):
  item=by_discount.get(str(Decimal(discount).normalize()))
  if item is None: return None
  unsold=int(item['expected_unsold_units']); ratio=Decimal(unsold)/Decimal(max(1,batch.quantity_available))
  risk='critical' if unsold and ((batch.expiry_date-date.today()).days<=1 or ratio>=Decimal('0.70')) else 'high' if ratio>=Decimal('0.35') else 'medium' if unsold else 'low'
  return {'strategy':name,**item,'estimated_waste_risk':risk}
 dynamic_discount=Decimal(rec.discount_basis_points)/Decimal('100')
 strategies=[scenario('Static pricing','0'),scenario('Fixed markdown baseline','20'),scenario('BargainIQ dynamic recommendation',str(dynamic_discount))]
 return {'label':'Estimated scenario comparison — not actual store performance.','methodology_note':'Each strategy uses the same stored demand forecast and economic assumptions; this is not an observed sales comparison.','strategies':[x for x in strategies if x]}
@router.get('/negotiation-summary')
def negotiation_summary(db:Session=Depends(get_db)):
 sessions=list(db.scalars(select(NegotiationSession)).all()); accepted=[x for x in sessions if x.status==NegotiationStatus.ACCEPTED]
 return {'total_sessions':len(sessions),'accepted_sessions':len(accepted),'acceptance_rate':(len(accepted)/len(sessions) if sessions else 0),'total_units_reserved':sum(x.agreed_quantity or 0 for x in accepted),'average_accepted_quantity':(sum(x.agreed_quantity or 0 for x in accepted)/len(accepted) if accepted else 0),'average_agreed_unit_price':str(sum((x.agreed_unit_price or Decimal('0')) for x in accepted)/len(accepted)) if accepted else None,'average_negotiation_rounds':(sum(x.buyer_offer_rounds_used for x in sessions)/len(sessions) if sessions else 0),'status_distribution':{s.value:sum(x.status==s for x in sessions) for s in NegotiationStatus},'note':'Accepted negotiations are inventory reservations only; no payment or completed sale is recorded.'}
@router.get('/model-performance')
def model_performance():
 path=ROOT/'ml'/'artifacts'/'model_metadata.json'
 if not path.is_file(): return {'available':False,'note':'No trained model artifact is available.'}
 chart=ROOT/'ml'/'reports'/'holdout_forecast.png'
 meta=json.loads(path.read_text(encoding='utf-8')); return {'available':True,'source_dataset':meta.get('source_dataset'),'number_of_series':meta.get('number_of_series'),'train_date_range':meta.get('train_date_range'),'test_date_range':meta.get('test_date_range'),'metrics':meta.get('metrics'),'holdout_chart_available':chart.is_file(),'holdout_chart_url':'/api/analytics/model-performance/holdout-chart' if chart.is_file() else None,'note':'Demand-model evaluation on selected historical data. This is not live store validation.'}
@router.get('/model-performance/holdout-chart')
def holdout_chart():
 chart=ROOT/'ml'/'reports'/'holdout_forecast.png'
 if not chart.is_file(): raise HTTPException(404,'No holdout chart is available.')
 return FileResponse(chart,media_type='image/png')
