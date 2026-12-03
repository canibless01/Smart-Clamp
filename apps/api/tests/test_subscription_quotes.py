"""Review-only billing foundation: approved rules and actual provider HTTP/SQL/Auth."""
import json,uuid
from test_api import LiveIntegration,ProviderFixture
from app.db import transaction,one,scalar,query
from sqlalchemy.exc import DBAPIError
class SubscriptionQuotes(LiveIntegration):
 def publish(self,key,value,client=None):
  client=client or self.client;info=client.get('/api/v1/ops/settings/'+key+'?scope_type=global',headers=self.headers(self.admin));self.assertEqual(info.status_code,200,info.json)
  response=client.post('/api/v1/ops/settings/'+key,headers=self.headers(self.admin),json={'scope_type':'global','expected_version':info.json['latest_version'],'value':value,'reason':'Isolated QA billing configuration; not a live merchant price.'});self.assertEqual(response.status_code,201,response.json)
 def setUp(self):
  super().setUp();self.admin=self.promote(self.user('homeowner'),'internal_superadmin');self.owner=self.user('homeowner');self.saved={};self.old_config={name:self.app.config.get(name) for name in ('PAYSTACK_SUBSCRIPTION_PLANS_JSON','BILLING_QUOTE_ATTEMPTS_PER_MINUTE')}
  for key,value in [('billing.plan_prices',{'currency':'NGN','basic':100000,'basic_pro':None,'pro':None}),('billing.discount_bps',{'quarterly':500,'yearly':1000}),('billing.grace_days',3)]:
   info=self.client.get('/api/v1/ops/settings/'+key+'?scope_type=global',headers=self.headers(self.admin));self.saved[key]=info.json['resolved']['configured_value'];self.publish(key,value)
  self.app.config['PAYSTACK_SUBSCRIPTION_PLANS_JSON']=json.dumps({'basic':{'monthly':'PLN_qamonth','quarterly':'PLN_qaquarter','yearly':'PLN_qayear'}})
  for i,(code,amount,interval) in enumerate([('PLN_qamonth',100000,'monthly'),('PLN_qaquarter',285000,'quarterly'),('PLN_qayear',1080000,'annually')]):ProviderFixture.plan_records[code]={'id':i+1,'plan_code':code,'amount':amount,'currency':'NGN','interval':interval}
 def tearDown(self):
  ProviderFixture.plan_callback=None
  for key,value in self.saved.items():self.publish(key,value)
  for key,value in self.old_config.items():
   if value is None:self.app.config.pop(key,None)
   else:self.app.config[key]=value
 def review(self,cadence='monthly',key=None,user=None,**extra):
  return self.client.post('/api/v1/users/me/subscription/quotes',headers=self.headers(user or self.owner,key),json={'plan':'basic','cadence':cadence,**extra})
 def test_approved_cadences_are_provider_verified_frozen_and_do_not_start_checkout(self):
  self.assertEqual(self.client.get('/api/v1/users/me/subscription/options').status_code,401)
  self.assertEqual(self.client.post('/api/v1/users/me/subscription/quotes',json={'plan':'basic','cadence':'monthly'}).status_code,401)
  for cadence,amount in [('monthly',100000),('quarterly',285000),('yearly',1080000)]:
   response=self.review(cadence);self.assertEqual(response.status_code,201,response.json);self.assertEqual(response.json['amount_kobo'],amount);self.assertFalse(response.json['checkout_available'])
   with self.app.app_context(),transaction() as c:
    record=one(c,'SELECT snapshot FROM subscription_quotes WHERE id=:id',id=response.json['id'])['snapshot'];self.assertEqual(record['rules']['grace_days']['value'],3);self.assertEqual(record['scope'],'global')
  with self.app.app_context(),transaction() as c:
   with self.assertRaises(DBAPIError):
    with c.begin_nested():query(c,'UPDATE subscription_quotes SET amount_kobo=1 WHERE id=:id',id=response.json['id'])
  self.assertEqual(len(ProviderFixture.plan_requests),3)
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['status'],'not_subscribed')
 def test_replays_are_scoped_and_different_body_conflicts(self):
  key=str(uuid.uuid4());first=self.review(key=key);again=self.review(key=key);self.assertEqual(first.status_code,201);self.assertEqual(again.json['id'],first.json['id']);self.assertEqual(len(ProviderFixture.plan_requests),1)
  self.assertEqual(self.review('yearly',key=key).status_code,409)
  other=self.user('homeowner');response=self.review(key=key,user=other);self.assertEqual(response.status_code,201,response.json);self.assertNotEqual(response.json['id'],first.json['id'])
  self.assertEqual(self.review(user_id=other['id']).status_code,400)
 def test_mismatched_provider_does_not_create_a_quote(self):
  original=dict(ProviderFixture.plan_records['PLN_qamonth'])
  for field,value in [('amount',1),('currency','USD'),('interval','weekly'),('plan_code','PLN_other'),('id',True)]:
   ProviderFixture.plan_records['PLN_qamonth']={**original,field:value}
   response=self.review();self.assertEqual(response.status_code,409,response.json);self.assertEqual(response.json['code'],'billing_plan_mismatch')
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM subscription_quotes WHERE user_id=:uid',uid=self.owner['id']),0)
 def test_changed_price_during_provider_read_requires_new_review(self):
  def change():
   ProviderFixture.plan_callback=None
   with self.app.test_client() as client:self.publish('billing.plan_prices',{'currency':'NGN','basic':200000,'basic_pro':None,'pro':None},client)
  ProviderFixture.plan_callback=change;response=self.review();self.assertEqual(response.status_code,409,response.json);self.assertEqual(response.json['code'],'billing_price_changed')
 def test_failed_provider_attempts_are_bounded_and_unsupported_inputs_fail(self):
  self.app.config['BILLING_QUOTE_ATTEMPTS_PER_MINUTE']='2';ProviderFixture.plan_records={}
  self.assertEqual(self.review().status_code,503);self.assertEqual(self.review().status_code,503);limited=self.review();self.assertEqual(limited.status_code,429,limited.json);self.assertTrue(1<=int(limited.headers['Retry-After'])<=60)
  self.assertEqual(self.review(cadence=[]).status_code,400)
  self.app.config['PAYSTACK_SUBSCRIPTION_PLANS_JSON']='{"basic":{"monthly":"https://untrusted.example"}}';response=self.client.get('/api/v1/users/me/subscription/options',headers=self.headers(self.owner));self.assertEqual(response.status_code,503);self.assertNotIn('untrusted',response.json['message'])
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(SubscriptionQuotes,name,None)
del LiveIntegration
