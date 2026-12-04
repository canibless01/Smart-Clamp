"""Private financial exports/pages. Historical volume rows are explicit isolated SQL QA fixtures."""
import csv,io
from test_joint_purchase import JointPurchase
from app.db import transaction,query
class BillingHistory(JointPurchase):
 def seed(self,count=104):
  q=self.quote();self.assertEqual(self.allocation(q).status_code,201);p=self.paid(q);self.attest(self.tenants[0],p)
  with self.app.app_context(),transaction() as c:
   # Clone persisted source facts only to exercise page boundaries; no live charges or wallet funding.
   query(c,"""WITH qnew AS (
    INSERT INTO quotes(destination_token,amount_kobo,wallet_value_kobo,markup_kobo,fee_kobo,units_mwh,tariff_version,expires_at,wallet_id,destination_meter_id,destination_meter_number,destination_service_id)
    SELECT q.destination_token,q.amount_kobo,q.wallet_value_kobo,q.markup_kobo,q.fee_kobo,q.units_mwh,q.tariff_version,q.expires_at,q.wallet_id,q.destination_meter_id,q.destination_meter_number,q.destination_service_id FROM quotes q CROSS JOIN generate_series(1,:count) WHERE q.id=:qid RETURNING *
   ), pnew AS (
    INSERT INTO payments(quote_id,payer_id,provider_reference,status_token,payment_state,vending_state,credit_state,amount_kobo,units_mwh,delivered_units_mwh)
    SELECT id,:uid,'qa-history-'||id::text,'qa-history-token-'||id::text,'verified','confirmed','available',amount_kobo,units_mwh,5000000 FROM qnew RETURNING *
   ), plans AS (
    INSERT INTO joint_purchase_plans(quote_id,payer_id,building_id,source_snapshot,content_hash)
    SELECT qnew.id,j.payer_id,j.building_id,j.source_snapshot,j.content_hash FROM qnew CROSS JOIN joint_purchase_plans j WHERE j.quote_id=:qid
   ), receipts AS (
    INSERT INTO joint_purchase_receipts(payment_id,wallet_id,beneficiary_id,room_label,units_mwh,value_kobo,source)
    SELECT pnew.id,r.wallet_id,r.beneficiary_id,:label,r.units_mwh,r.value_kobo,r.source FROM pnew CROSS JOIN joint_purchase_receipts r WHERE r.payment_id=:pid AND r.beneficiary_id=:uid
   ) INSERT INTO joint_allocation_reviews(payment_id,reason,status,meter_entry_attested_at)
     SELECT id,'qa_history_fixture','released',now() FROM pnew""",count=count,qid=q['id'],pid=p['id'],uid=self.tenants[0]['id'],label='=QA historical label')
  return p
 def csv(self,kind,user):
  response=self.client.get('/api/v1/users/me/billing-export.csv?kind='+kind,headers=self.headers(user));self.assertEqual(response.status_code,200);self.assertIn('no-store',response.headers['Cache-Control']);return list(csv.DictReader(io.StringIO(response.data.decode('utf-8-sig'))))
 def test_shared_history_pages_are_complete_private_and_stable_when_new_rows_exist(self):
  self.seed();path='/api/v1/users/me/shared-purchase-receipts';first=self.client.get(path,headers=self.headers(self.tenants[0]));self.assertEqual(first.status_code,200,first.json);self.assertEqual(len(first.json['items']),100)
  self.seed(0) # A genuinely new isolated provider-backed purchase arrives between pages.
  second=self.client.get(path+'?before='+first.json['next_cursor'],headers=self.headers(self.tenants[0]));self.assertEqual(second.status_code,200,second.json);self.assertEqual(len(second.json['items']),5);self.assertIsNone(second.json['next_cursor'])
  self.assertFalse({(x['payment_id'],x['wallet_id']) for x in first.json['items']}&{(x['payment_id'],x['wallet_id']) for x in second.json['items']})
  self.assertEqual(self.client.get(path+'?before='+first.json['next_cursor'],headers=self.headers(self.tenants[1])).status_code,404)
  self.assertEqual(len(self.csv('shared',self.tenants[0])),106);self.assertEqual(len(self.csv('shared',self.tenants[1])),2)
 def test_review_pagination_rechecks_relationship_and_does_not_repeat_records(self):
  self.seed();path='/api/v1/billing/allocation-reviews';first=self.client.get(path,headers=self.headers(self.tenants[0]));self.assertEqual(len(first.json['items']),100)
  second=self.client.get(path+'?before='+first.json['next_cursor'],headers=self.headers(self.tenants[0]));self.assertEqual(second.status_code,200,second.json);self.assertEqual(len(second.json['items']),4);self.assertIsNone(second.json['next_cursor'])
  self.assertFalse({x['id'] for x in first.json['items']}&{x['id'] for x in second.json['items']});stranger=self.user();self.assertEqual(self.client.get(path+'?before='+first.json['next_cursor'],headers=self.headers(stranger)).status_code,404)
 def test_exports_scope_exact_values_unknown_dates_and_spreadsheet_formula_safety(self):
  p=self.seed(2);shared=self.csv('shared',self.tenants[0]);self.assertEqual(len(shared),3);self.assertTrue(any(row['room_label'].startswith("'=QA") for row in shared));self.assertTrue(all(row['units_mwh'].isdigit() and row['value_kobo'].isdigit() for row in shared))
  electricity=self.csv('electricity',self.tenants[0]);self.assertEqual(len(electricity),3);self.assertEqual(electricity[0]['delivered_units_mwh'],'5000000');self.assertNotIn('destination_meter_number',electricity[0]);self.assertEqual(self.csv('electricity',self.tenants[1]),[])
  self.assertEqual(self.csv('platform',self.tenants[0]),[])
  pending=self.quote();self.checkout(pending);rows=self.csv('electricity',self.tenants[0]);self.assertEqual(rows[0]['delivered_units_mwh'],'');self.assertEqual(rows[0]['credited_at'],'')
  self.assertEqual(self.client.get('/api/v1/users/me/billing-export.csv?kind=anything',headers=self.headers(self.tenants[0])).status_code,400)
 def test_streamed_export_includes_more_than_one_database_page(self):
  self.seed(1004);self.assertEqual(len(self.csv('electricity',self.tenants[0])),1005);self.assertEqual(len(self.csv('shared',self.tenants[0])),1005)
for name in dir(JointPurchase):
 if name.startswith('test_') and name not in BillingHistory.__dict__:setattr(BillingHistory,name,None)
del JointPurchase

from test_platform_billing import PlatformBilling
class PlatformHistoryExport(PlatformBilling):
 def test_verified_platform_export_retains_unknown_payment_time_and_own_scope(self):
  _,payment=self.start();record,code=self.settle(payment);record['paid_at']=None
  result=self.client.get('/api/v1/users/me/subscription/checkouts/'+str(payment['id']),headers=self.headers(self.owner));self.assertTrue(result.json['payment_confirmed'])
  response=self.client.get('/api/v1/users/me/billing-export.csv?kind=platform',headers=self.headers(self.owner));self.assertEqual(response.status_code,200);data=list(csv.DictReader(io.StringIO(response.data.decode('utf-8-sig'))));self.assertEqual(len(data),1);self.assertEqual(data[0]['paid_at'],'');self.assertEqual(data[0]['amount_kobo'],'100000');self.assertEqual(data[0]['plan'],'basic');self.assertNotIn('customer_code',data[0])
  stranger=self.user();other=self.client.get('/api/v1/users/me/billing-export.csv?kind=platform',headers=self.headers(stranger));self.assertEqual(list(csv.DictReader(io.StringIO(other.data.decode('utf-8-sig')))),[])
for name in dir(PlatformBilling):
 if name.startswith('test_') and name not in PlatformHistoryExport.__dict__:setattr(PlatformHistoryExport,name,None)
del PlatformBilling
