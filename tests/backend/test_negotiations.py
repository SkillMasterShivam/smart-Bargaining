from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.entities import InventoryBatch, PricingRecommendation, Product
from app.models.enums import ForecastSource, PricingDecisionStatus, WasteRisk
from app.services.negotiation import concession

REF=date(2026,11,28)
def client_for(tmp_path:Path):
 engine=create_engine(f"sqlite:///{tmp_path/'n.db'}",connect_args={'check_same_thread':False});Base.metadata.create_all(engine);Factory=sessionmaker(bind=engine,class_=Session)
 def override():
  db=Factory()
  try: yield db
  finally: db.close()
 app.dependency_overrides[get_db]=override; return TestClient(app),Factory
def setup(db:Session,qty=10):
 p=Product(name='Test food',category='Dairy',unit='pack',regular_price=Decimal('5.00'),unit_cost=Decimal('2.00'),active=True);db.add(p);db.flush();b=InventoryBatch(product_id=p.id,batch_code='TEST-N1',received_date=REF,expiry_date=date(2026,11,30),quantity_received=qty,quantity_available=qty);db.add(b);db.flush();db.add(PricingRecommendation(inventory_batch_id=b.id,recommended_price=Decimal('4.00'),minimum_allowed_price=Decimal('3.00'),regular_price=Decimal('5.00'),expected_units_sold=qty,waste_risk=WasteRisk.LOW,reason='test',forecast_source=ForecastSource.SYNTHETIC_DEMO,decision_status=PricingDecisionStatus.DRAFT));db.commit();return p,b
def test_negotiation_floor_counter_reservation_and_closed_guard(tmp_path:Path):
 client,Factory=client_for(tmp_path)
 try:
  with Factory() as db:
   p,b=setup(db); product_id,batch_id=p.id,b.id
  below=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Buyer','requested_quantity':4,'offered_unit_price':'2.00'});assert below.status_code==200;assert below.json()['status']=='rejected'
  start=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Buyer','requested_quantity':4,'offered_unit_price':'3.20'});assert start.status_code==200;payload=start.json();assert payload['status']=='countered';counter=payload['offers'][-1];assert Decimal(counter['price'])>=Decimal('3.00') and Decimal(counter['price'])<=Decimal('4.00')
  accepted=client.post(f"/api/negotiations/sessions/{payload['id']}/accept-counteroffer?reference_date={REF}");assert accepted.status_code==200;assert accepted.json()['status']=='accepted';again=client.post(f"/api/negotiations/sessions/{payload['id']}/accept-counteroffer?reference_date={REF}");assert again.status_code==200
  assert any(offer['decision']=='accept' and offer['actor']=='buyer' for offer in accepted.json()['offers'])
  with Factory() as db: assert db.get(InventoryBatch,batch_id).quantity_available==6;assert db.get(Product,product_id).regular_price==Decimal('5.00')
 finally: app.dependency_overrides.clear()

def test_negotiation_rejects_unsellable_missing_recommendation_and_excess_quantity(tmp_path:Path):
 client,Factory=client_for(tmp_path)
 try:
  with Factory() as db:
   _,batch=setup(db); batch_id=batch.id
   expired=InventoryBatch(product_id=batch.product_id,batch_code='EXPIRED',received_date=date(2026,11,20),expiry_date=date(2026,11,27),quantity_received=2,quantity_available=2);db.add(expired)
   sold=InventoryBatch(product_id=batch.product_id,batch_code='SOLD',received_date=REF,expiry_date=date(2026,11,30),quantity_received=2,quantity_available=0);db.add(sold);db.commit();expired_id=expired.id;sold_id=sold.id
  for bad_id in (9999,expired_id,sold_id):
   response=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':bad_id,'buyer_name':'Buyer','requested_quantity':1,'offered_unit_price':'4.00'});assert response.status_code==422
  too_many=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Buyer','requested_quantity':11,'offered_unit_price':'4.00'});assert too_many.status_code==422
 finally: app.dependency_overrides.clear()

def test_negotiation_caps_acceptance_limits_rounds_and_persists_explanations(tmp_path:Path):
 client,Factory=client_for(tmp_path)
 try:
  with Factory() as db: _,batch=setup(db);batch_id=batch.id
  accepted=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Buyer','requested_quantity':2,'offered_unit_price':'99.00'});assert accepted.status_code==200;assert accepted.json()['status']=='accepted';assert Decimal(accepted.json()['agreed_unit_price'])==Decimal('4.00');assert accepted.json()['offers'][-1]['reasoning']
  start=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Rounds','requested_quantity':1,'offered_unit_price':'3.20'}).json();assert start['status']=='countered'
  second=client.post(f"/api/negotiations/sessions/{start['id']}/buyer-offers?reference_date={REF}",json={'offered_unit_price':'3.20'}).json();assert second['status']=='countered'
  third=client.post(f"/api/negotiations/sessions/{start['id']}/buyer-offers?reference_date={REF}",json={'offered_unit_price':'3.20'});assert third.status_code==200;assert third.json()['status']=='rejected';assert third.json()['offers'][-1]['reasoning']=='Round limit reached.'
 finally: app.dependency_overrides.clear()

def test_cancelled_session_and_insufficient_stock_are_protected(tmp_path:Path):
 client,Factory=client_for(tmp_path)
 try:
  with Factory() as db: _,batch=setup(db);batch_id=batch.id
  cancelled=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Cancel','requested_quantity':1,'offered_unit_price':'3.20'}).json();assert client.post(f"/api/negotiations/sessions/{cancelled['id']}/cancel").status_code==200
  assert client.post(f"/api/negotiations/sessions/{cancelled['id']}/buyer-offers?reference_date={REF}",json={'offered_unit_price':'3.20'}).status_code==422
  pending=client.post(f'/api/negotiations/sessions?reference_date={REF}',json={'batch_id':batch_id,'buyer_name':'Stock race','requested_quantity':2,'offered_unit_price':'3.20'}).json()
  with Factory() as db: db.get(InventoryBatch,batch_id).quantity_available=1;db.commit()
  rejected=client.post(f"/api/negotiations/sessions/{pending['id']}/accept-counteroffer?reference_date={REF}");assert rejected.status_code==409;assert 'Insufficient' in rejected.json()['detail']
 finally: app.dependency_overrides.clear()

def test_concession_increases_for_urgency_quantity_and_later_rounds():
 base=SimpleNamespace(requested_quantity=1,locked_available_quantity=10,buyer_offer_rounds_used=1)
 urgent=SimpleNamespace(requested_quantity=1,locked_available_quantity=10,buyer_offer_rounds_used=1)
 large_late=SimpleNamespace(requested_quantity=10,locked_available_quantity=10,buyer_offer_rounds_used=3)
 assert concession(base,5)<concession(urgent,1)<concession(large_late,1)<=Decimal('1')

def test_analytics_comparison_keeps_dynamic_strategy_when_discount_is_zero(tmp_path:Path):
 client,Factory=client_for(tmp_path)
 try:
  with Factory() as db:
   _,batch=setup(db);rec=db.scalar(select(PricingRecommendation));rec.candidates_json=json.dumps([
    {'candidate_price':'5.00','discount_percentage':'0','expected_units_sold':2,'expected_unsold_units':8,'expected_revenue':'10.00','expected_net_recovery':'5.00'},
    {'candidate_price':'4.00','discount_percentage':'20','expected_units_sold':5,'expected_unsold_units':5,'expected_revenue':'20.00','expected_net_recovery':'10.00'},
   ]);rec.discount_basis_points=0;db.commit();batch_id=batch.id
  response=client.get(f'/api/analytics/pricing-comparison?batch_id={batch_id}');assert response.status_code==200
  assert [item['strategy'] for item in response.json()['strategies']]==['Static pricing','Fixed markdown baseline','BargainIQ dynamic recommendation']
 finally: app.dependency_overrides.clear()
