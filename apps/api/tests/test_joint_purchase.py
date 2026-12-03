"""Shared NEW-vend allocation uses real isolated Auth/SQL and signed provider callbacks."""
import uuid
from test_api import LiveIntegration,ProviderFixture
from app.db import transaction,one,query,scalar,rows
class JointPurchase(LiveIntegration):
 def setUp(self):
  super().setUp();self.old_flag=self.app.config.get('SHARED_PURCHASES_ENABLED');self.app.config['SHARED_PURCHASES_ENABLED']='true'
  self.landlord=self.user('landlord');self.tenants=[self.user('tenant'),self.user('tenant')];self.devices=[self.provision(self.landlord) for _ in range(2)]
  created=self.client.post('/api/v1/buildings',headers=self.headers(self.landlord),json={'name':'Isolated joint-purchase QA','address':'QA','meter_type':'with_meter'});self.assertEqual(created.status_code,201,created.json);self.bid=created.json['building_id']
  self.rooms=[]
  with self.app.app_context(),transaction() as c:
   meter=scalar(c,'SELECT linked_meter_id FROM devices WHERE id=:id',id=self.devices[0]['id'])
   query(c,'INSERT INTO building_payment_destinations(building_id,linked_meter_id,tariff_version,configured_by) VALUES(:bid,:meter,:rate,:uid)',bid=self.bid,meter=meter,rate=self.devices[0]['wallet']['tariff_version'],uid=self.landlord['id'])
   for index,(tenant,dev) in enumerate(zip(self.tenants,self.devices)):
    room=one(c,'INSERT INTO rooms(building_id,label) VALUES(:bid,:label) RETURNING id',bid=self.bid,label='QA room '+str(index+1))['id'];self.rooms.append(room)
    query(c,'UPDATE devices SET building_id=:bid,room_id=:room,linked_meter_id=:meter WHERE id=:id',bid=self.bid,room=room,meter=meter,id=dev['id'])
    query(c,'INSERT INTO occupancies(room_id,tenant_id) VALUES(:room,:uid)',room=room,uid=tenant['id'])
 def tearDown(self):
  if self.old_flag is None:self.app.config.pop('SHARED_PURCHASES_ENABLED',None)
  else:self.app.config['SHARED_PURCHASES_ENABLED']=self.old_flag
  super().tearDown()
 def quote(self):
  result=self.client.post('/api/v1/payments/quotes',headers=self.headers(self.tenants[0]),json={'destination_token':self.devices[0]['wallet']['payment_token'],'amount_kobo':50000});self.assertEqual(result.status_code,201,result.json);return result.json
 def allocation(self,q,shares=(3333,6667),user=None):
  return self.client.post('/api/v1/payments/quotes/'+q['id']+'/allocation',headers=self.headers(user or self.tenants[0]),json={'items':[{'wallet_id':str(dev['wallet']['id']),'share_bps':share} for dev,share in zip(self.devices,shares)],'gift_consent':True})
 def checkout(self,q,user=None):
  return self.client.post('/api/v1/payments/checkout',headers=self.headers(user or self.tenants[0]),json={'quote_id':q['id'],'payer_email':'qa-joint@example.test'})
 def paid(self,q):
  result=self.checkout(q);self.assertEqual(result.status_code,202,result.json)
  with self.app.app_context(),transaction() as c:payment=dict(one(c,'SELECT * FROM payments WHERE id=:id',id=result.json['id']))
  self.assertEqual(self.signed_webhook(payment).status_code,200);self.drain();return payment
 def test_tenant_freezes_optional_gift_without_landlord_spending_or_other_balance_disclosure(self):
  q=self.quote();result=self.client.get('/api/v1/wallets/'+str(self.devices[0]['wallet']['id'])+'/share-options',headers=self.headers(self.tenants[0]));self.assertEqual(result.status_code,200,result.json);self.assertEqual(len(result.json['items']),2);self.assertNotIn('available_mwh',str(result.json));self.assertNotIn(self.tenants[1]['phone'],str(result.json))
  self.assertEqual(self.allocation(q,user=self.landlord).status_code,404);self.assertEqual(self.allocation(q,shares=(3333,3333)).status_code,400)
  self.assertEqual(self.allocation(q).status_code,201);self.assertEqual(self.allocation(q).status_code,200);self.assertEqual(self.allocation(q,shares=(5000,5000)).status_code,409);self.assertEqual(self.checkout(q,user=self.tenants[1]).status_code,404)
 def test_actual_vend_units_and_value_are_conserved_and_credited_exactly_once(self):
  q=self.quote();self.assertEqual(self.allocation(q).status_code,201);ProviderFixture.vend_units='7.000001 kWh';payment=self.paid(q)
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT sum(available_mwh) FROM wallets WHERE id=ANY(CAST(:ids AS uuid[]))',ids=[dev['wallet']['id'] for dev in self.devices]),0)
  self.attest(self.tenants[0],payment)
  with self.app.app_context(),transaction() as c:
   credit=rows(c,'SELECT * FROM joint_purchase_receipts WHERE payment_id=:id',id=payment['id']);self.assertEqual(sum(item['units_mwh'] for item in credit),7000001);self.assertEqual(sum(item['value_kobo'] for item in credit),q['wallet_value_kobo']);self.assertEqual(len(credit),2)
   self.assertEqual(scalar(c,'SELECT sum(credited_mwh) FROM energy_credit_lots WHERE payment_id=:id',id=payment['id']),7000001)
   for dev in self.devices:
    self.assertIsNone(scalar(c,'SELECT relay_observed FROM devices WHERE id=:id',id=dev['id']))
    self.assertEqual(scalar(c,'SELECT reserved_mwh FROM wallets WHERE id=:id',id=dev['wallet']['id']),0)
  for tenant in self.tenants:
   receipt=self.client.get('/api/v1/users/me/shared-purchase-receipts',headers=self.headers(tenant));self.assertEqual(len(receipt.json['items']),1)
  self.assertEqual(self.client.get('/api/v1/users/me/shared-purchase-receipts',headers=self.headers(self.landlord)).json['items'],[])
  self.assertEqual(self.signed_webhook(payment).status_code,200)
  with self.app.app_context():
   from app.work import release_credit
   with transaction() as c:release_credit(c,payment['id'])
   with transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id',id=payment['id']),2)
 def test_resident_change_holds_all_credit_instead_of_redirecting_gift(self):
  q=self.quote();self.assertEqual(self.allocation(q,shares=(5000,5000)).status_code,201);payment=self.paid(q)
  replacement=self.user('tenant')
  with self.app.app_context(),transaction() as c:
   query(c,'UPDATE occupancies SET end_at=now() WHERE room_id=:room AND end_at IS NULL',room=self.rooms[1]);query(c,'INSERT INTO occupancies(room_id,tenant_id) VALUES(:room,:uid)',room=self.rooms[1],uid=replacement['id'])
  result=self.client.post('/api/v1/payments/'+str(payment['id'])+'/confirm-meter-entry',headers=self.headers(self.tenants[0]),json={'confirmed':True});self.assertEqual(result.status_code,409,result.json);self.assertEqual(result.json['code'],'allocation_scope_changed')
  with self.app.app_context(),transaction() as c:
   self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id',id=payment['id']),0);self.assertEqual(scalar(c,'SELECT credit_state FROM payments WHERE id=:id',id=payment['id']),'reserved')
 def test_changed_recipient_or_paused_feature_prevents_a_new_provider_charge(self):
  q=self.quote();self.assertEqual(self.allocation(q).status_code,201);before=ProviderFixture.initializations
  self.app.config['SHARED_PURCHASES_ENABLED']='false';self.assertEqual(self.checkout(q).status_code,503);self.app.config['SHARED_PURCHASES_ENABLED']='true'
  with self.app.app_context(),transaction() as c:query(c,'UPDATE occupancies SET end_at=now() WHERE room_id=:room AND end_at IS NULL',room=self.rooms[1])
  self.assertEqual(self.checkout(q).status_code,409);self.assertEqual(ProviderFixture.initializations,before)
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM payments WHERE quote_id=:id',id=q['id']),0)

for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in JointPurchase.__dict__:setattr(JointPurchase,name,None)
del LiveIntegration
