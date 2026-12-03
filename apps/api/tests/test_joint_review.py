"""Held new-vend resolution: independent finance plus explicit agreement of every affected user."""
from test_joint_purchase import JointPurchase
from app.db import transaction,one,query,scalar
class JointReview(JointPurchase):
 def hold(self):
  q=self.quote();self.assertEqual(self.allocation(q,shares=(5000,5000)).status_code,201);payment=self.paid(q);replacement=self.user('tenant')
  with self.app.app_context(),transaction() as c:
   query(c,'UPDATE occupancies SET end_at=now() WHERE room_id=:room AND end_at IS NULL',room=self.rooms[1]);query(c,'INSERT INTO occupancies(room_id,tenant_id) VALUES(:room,:uid)',room=self.rooms[1],uid=replacement['id'])
  attempted=self.client.post('/api/v1/payments/'+str(payment['id'])+'/confirm-meter-entry',headers=self.headers(self.tenants[0]),json={'confirmed':True});self.assertEqual(attempted.status_code,409,attempted.json)
  listed=self.client.get('/api/v1/billing/allocation-reviews',headers=self.headers(self.tenants[0]));self.assertEqual(len(listed.json['items']),1,listed.json);rid=listed.json['items'][0]['id']
  return payment,replacement,rid
 def get(self,rid,user):
  result=self.client.get('/api/v1/billing/allocation-reviews/'+str(rid),headers=self.headers(user));self.assertEqual(result.status_code,200,result.json);return result.json
 def action(self,rid,user,action,data):
  if action=='release':data={**data,'review_confirmed':True}
  return self.client.post('/api/v1/billing/allocation-reviews/'+str(rid)+'/'+action,headers=self.headers(user),json=data)
 def propose(self,rid,finance):
  state=self.get(rid,finance);result=self.action(rid,finance,'proposal',{'version':state['version'],'items':[{'wallet_id':str(dev['wallet']['id']),'share_bps':5000} for dev in self.devices],'party_note':'Room occupancy changed. Please review only your own revised electricity share.'});self.assertEqual(result.status_code,201,result.json);return result.json['proposal_id']
 def test_hold_is_durable_private_and_requires_all_original_and_new_participants(self):
  payment,replacement,rid=self.hold();outsider=self.user();self.assertEqual(self.client.get('/api/v1/billing/allocation-reviews/'+rid,headers=self.headers(outsider)).status_code,404)
  finance=self.promote(self.user('homeowner'),'internal_finance');state=self.get(rid,finance);self.assertIsNotNone(state['meter_entry_attested_at']);self.assertEqual(self.action(rid,finance,'claim',{'version':state['version']}).status_code,200)
  proposal=self.propose(rid,finance);state=self.get(rid,finance);self.assertEqual(state['consent_counts']['required'],3)
  previous=self.get(rid,self.tenants[1]);self.assertEqual(previous['own_proposed_shares'],[]);self.assertEqual(len(previous['own_original_shares']),1);self.assertNotIn('proposed_shares',previous);self.assertNotIn('choices',previous)
  self.assertEqual(self.action(rid,finance,'release',{'version':state['version'],'proposal_id':proposal}).status_code,409)
  self.assertEqual(self.action(rid,finance,'consent',{'proposal_id':proposal,'accepted':True}).status_code,404)
  for user in [self.tenants[0],self.tenants[1],replacement]:self.assertEqual(self.action(rid,user,'consent',{'proposal_id':proposal,'accepted':True}).status_code,200)
  self.assertEqual(self.action(rid,replacement,'consent',{'proposal_id':proposal,'accepted':True}).status_code,200)
  ready=self.get(rid,finance);self.assertEqual(ready['status'],'ready');released=self.action(rid,finance,'release',{'version':ready['version'],'proposal_id':proposal});self.assertEqual(released.status_code,200,released.json)
  with self.app.app_context(),transaction() as c:
   self.assertEqual(scalar(c,'SELECT sum(units_mwh) FROM joint_purchase_receipts WHERE payment_id=:id',id=payment['id']),5000000)
   self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id AND beneficiary_id=:uid',id=payment['id'],uid=self.tenants[1]['id']),0)
   self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id AND beneficiary_id=:uid',id=payment['id'],uid=replacement['id']),1)
   self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id AND resolution_id=:proposal',id=payment['id'],proposal=proposal),2)
  self.assertEqual(self.action(rid,finance,'release',{'version':ready['version'],'proposal_id':proposal}).status_code,409)
  repeated=self.client.post('/api/v1/payments/'+str(payment['id'])+'/confirm-meter-entry',headers=self.headers(self.tenants[0]),json={'confirmed':True});self.assertEqual(repeated.status_code,200,repeated.json)
 def test_scope_change_after_everyone_agrees_still_prevents_release(self):
  payment,replacement,rid=self.hold();finance=self.promote(self.user('homeowner'),'internal_finance');self.action(rid,finance,'claim',{'version':self.get(rid,finance)['version']});proposal=self.propose(rid,finance)
  for user in [self.tenants[0],self.tenants[1],replacement]:self.action(rid,user,'consent',{'proposal_id':proposal,'accepted':True})
  with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET linked_meter_id=NULL WHERE id=:id',id=self.devices[1]['id'])
  result=self.action(rid,finance,'release',{'version':self.get(rid,finance)['version'],'proposal_id':proposal});self.assertEqual(result.status_code,409,result.json)
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM joint_purchase_receipts WHERE payment_id=:id',id=payment['id']),0)
 def test_decline_and_superseded_proposals_never_reuse_old_consent(self):
  payment,replacement,rid=self.hold();finance=self.promote(self.user('homeowner'),'internal_finance');self.action(rid,finance,'claim',{'version':self.get(rid,finance)['version']});first=self.propose(rid,finance)
  self.action(rid,self.tenants[0],'consent',{'proposal_id':first,'accepted':True});self.action(rid,self.tenants[1],'consent',{'proposal_id':first,'accepted':False})
  second=self.propose(rid,finance);self.assertNotEqual(first,second);self.assertEqual(self.get(rid,finance)['consent_counts']['accepted'],0)
  self.assertEqual(self.action(rid,replacement,'consent',{'proposal_id':first,'accepted':True}).status_code,409)
  self.assertEqual(self.action(rid,finance,'release',{'version':self.get(rid,finance)['version'],'proposal_id':second}).status_code,409)
 def test_finance_cannot_review_its_own_financial_interest(self):
  payment,replacement,rid=self.hold();self.promote(self.tenants[0],'internal_finance');result=self.action(rid,self.tenants[0],'claim',{'version':self.get(rid,self.tenants[0])['version']});self.assertEqual(result.status_code,403,result.json)
for name in dir(JointPurchase):
 if name.startswith('test_') and name not in JointReview.__dict__:setattr(JointReview,name,None)
del JointPurchase
