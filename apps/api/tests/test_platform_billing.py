"""Complete hosted recurring-plan flow against real Auth/SQL and provider HTTP fixtures."""
import hashlib,hmac,json,uuid
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from test_subscription_quotes import SubscriptionQuotes
from test_api import ProviderFixture
from app.db import transaction,one,scalar,query
from app.platform_billing import process_due,effective_tier,recover_payments
class PlatformBilling(SubscriptionQuotes):
 def setUp(self):
  super().setUp();self.previous_enabled=self.app.config.get('PLATFORM_SUBSCRIPTIONS_ENABLED');self.app.config['PLATFORM_SUBSCRIPTIONS_ENABLED']='true'
  from app.live_auth import legal_versions
  with self.app.app_context():versions=legal_versions()
  self.email='platform-'+uuid.uuid4().hex+'@example.test'
  response=self.client.post('/api/v1/auth/signup',json={'email':self.email,'password':'QA-platform-password-42','full_name':'Isolated billing QA','role':'homeowner','accepted_terms':True,**versions});self.assertEqual(response.status_code,200,response.json)
  self.owner={'id':response.json['user_id'],'token':response.json['access_token']};self.device=self.provision(self.owner)
 def tearDown(self):
  if self.previous_enabled is None:self.app.config.pop('PLATFORM_SUBSCRIPTIONS_ENABLED',None)
  else:self.app.config['PLATFORM_SUBSCRIPTIONS_ENABLED']=self.previous_enabled
  super().tearDown()
 def start(self):
  quote=self.review();self.assertEqual(quote.status_code,201,quote.json)
  response=self.client.post('/api/v1/users/me/subscription/checkout',headers=self.headers(self.owner),json={'quote_id':quote.json['id'],'accept_recurring':True});self.assertEqual(response.status_code,202,response.json)
  with self.app.app_context(),transaction() as c:item=dict(one(c,'SELECT * FROM platform_checkouts WHERE id=:id',id=response.json['id']))
  return quote.json,item
 def settle(self,item):
  record=ProviderFixture.records[item['provider_reference']];record.update(status='success',paid_at=datetime.now(timezone.utc).isoformat(),id=1000+len(ProviderFixture.records))
  code='SUB_qa'+uuid.uuid4().hex
  ProviderFixture.platform_subscriptions[code]={'subscription_code':code,'customer':dict(record['customer']),'plan':dict(record['plan']),'amount':record['amount'],'status':'active','next_payment_date':(datetime.now(timezone.utc)+timedelta(days=30)).isoformat(),'createdAt':datetime.now(timezone.utc).isoformat(),'email_token':'PRIVATE_QA_EMAIL_TOKEN','authorization':{'authorization_code':'AUTH_private_fixture_must_not_persist'}}
  return record,code
 def event(self,event,data):
  raw=json.dumps({'event':event,'data':data},separators=(',',':')).encode();signature=hmac.new(self.settings['PAYSTACK_SECRET_KEY'].encode(),raw,hashlib.sha512).hexdigest()
  return self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'x-paystack-signature':signature})
 def test_checkout_requires_explicit_consent_verified_contact_and_resumes_one_intent(self):
  quote=self.review().json;path='/api/v1/users/me/subscription/checkout'
  self.assertEqual(self.client.post(path,headers=self.headers(self.owner),json={'quote_id':quote['id'],'accept_recurring':False}).status_code,400)
  other=self.user();self.assertEqual(self.client.post(path,headers=self.headers(other),json={'quote_id':quote['id'],'accept_recurring':True}).status_code,404)
  for _ in range(2):
   response=self.client.post(path,headers=self.headers(self.owner),json={'quote_id':quote['id'],'accept_recurring':True});self.assertEqual(response.status_code,202,response.json)
  self.assertEqual(len(ProviderFixture.platform_initializations),1);self.assertEqual(response.json['state'],'pending');self.assertFalse(response.json['payment_confirmed'])
  self.assertEqual(ProviderFixture.platform_initializations[0]['plan'],'PLN_qamonth')
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['status'],'not_subscribed')
 def test_payment_callback_grants_once_and_portal_cancel_is_provider_confirmed(self):
  quote,item=self.start();record,code=self.settle(item)
  # Browser success query alone does not grant access; only the provider read does.
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['plan'],'free')
  for _ in range(2):self.assertEqual(self.event('charge.success',record).status_code,202)
  with self.app.app_context():process_due()
  state=self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={});self.assertEqual(state.status_code,200,state.json);self.assertEqual(state.json['plan'],'basic');self.assertEqual(state.json['renewal'],'on')
  with self.app.app_context(),transaction() as c:
   self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE user_id=:uid',uid=self.owner['id']),1)
   self.assertEqual(one(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=self.device['wallet']['id'])['available_mwh'],0)
   self.assertIsNone(one(c,'SELECT relay_observed FROM devices WHERE id=:id',id=self.device['id'])['relay_observed'])
   self.assertEqual(scalar(c,"SELECT count(*) FROM ledger_transactions WHERE wallet_id=:id",id=self.device['wallet']['id']),0)
  portal=self.client.post('/api/v1/users/me/subscription/manage',headers=self.headers(self.owner),json={});self.assertEqual(portal.status_code,200,portal.json);self.assertTrue(portal.json['url'].startswith('https://paystack.com/manage/subscriptions/'))
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['renewal'],'on')
  ProviderFixture.platform_subscriptions[code]['status']='non-renewing';self.assertEqual(self.event('subscription.not_renew',ProviderFixture.platform_subscriptions[code]).status_code,202)
  with self.app.app_context():process_due()
  stopped=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json;self.assertEqual(stopped['renewal'],'off');self.assertEqual(stopped['status'],'active');self.assertEqual(stopped['paid_until'],state.json['paid_until'])
  other=self.user();self.assertEqual(self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(other)).status_code,404)
 def test_renewal_charge_and_invoice_duplicate_extend_exactly_once(self):
  _,item=self.start();record,code=self.settle(item);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={})
  before=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until']
  reference='renew-'+uuid.uuid4().hex;renewal={**record,'reference':reference,'id':2000,'paid_at':datetime.now(timezone.utc).isoformat()};ProviderFixture.records[reference]=renewal
  self.assertEqual(self.event('charge.success',renewal).status_code,202)
  invoice={'subscription':ProviderFixture.platform_subscriptions[code],'customer':record['customer'],'plan':record['plan'],'transaction':{'reference':reference,'id':2000},'authorization':{'authorization_code':'AUTH_not_for_storage'}}
  for _ in range(2):self.assertEqual(self.event('invoice.update',invoice).status_code,202)
  with self.app.app_context():process_due(20)
  after=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'];self.assertGreater(datetime.fromisoformat(after),datetime.fromisoformat(before))
  with self.app.app_context(),transaction() as c:
   self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE user_id=:uid',uid=self.owner['id']),2)
   text=str(one(c,"SELECT row_to_json(i) AS value FROM platform_billing_inbox i WHERE reference=:ref LIMIT 1",ref=reference)['value']);self.assertNotIn('AUTH_not_for_storage',text);self.assertNotIn('email_token',text)
 def test_unknown_initialize_and_failed_renewal_do_not_create_extra_payments_or_cut_power(self):
  ProviderFixture.init_mode='disconnect';quote,item=self.start();self.assertEqual(item['state'],'unknown')
  retry=self.client.post('/api/v1/users/me/subscription/checkout',headers=self.headers(self.owner),json={'quote_id':quote['id'],'accept_recurring':True});self.assertEqual(retry.status_code,202);self.assertEqual(len(ProviderFixture.platform_initializations),1)
  record,code=self.settle(item);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={})
  before=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'];self.assertEqual(self.event('invoice.payment_failed',{'subscription':ProviderFixture.platform_subscriptions[code],'customer':record['customer'],'plan':record['plan']}).status_code,202)
  with self.app.app_context():process_due()
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'],before)
  with self.app.app_context(),transaction() as c:
   profile=one(c,'SELECT id,subscription_tier FROM profiles WHERE id=:id',id=self.owner['id']);account=one(c,'SELECT * FROM platform_accounts WHERE user_id=:id',id=self.owner['id'])
   self.assertEqual(effective_tier(c,profile,now=account['paid_until']+timedelta(days=4)),'free')
   self.assertEqual(one(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=self.device['wallet']['id'])['available_mwh'],0)
 def test_wrong_amount_and_untrusted_management_url_fail_closed(self):
  _,item=self.start();record,code=self.settle(item);record['amount']=1
  response=self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.assertEqual(response.json['state'],'needs_review')
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE user_id=:uid',uid=self.owner['id']),0)
  record['amount']=100000;self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={});ProviderFixture.platform_portal_mode='invalid'
  response=self.client.post('/api/v1/users/me/subscription/manage',headers=self.headers(self.owner),json={});self.assertEqual(response.status_code,503,response.json)
 def test_electricity_payment_cannot_also_extend_platform_access(self):
  self.publish('billing.plan_prices',{'currency':'NGN','basic':50000,'basic_pro':None,'pro':None});ProviderFixture.plan_records['PLN_qamonth']['amount']=50000
  _,item=self.start();record,code=self.settle(item);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={})
  before=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until']
  payer=self.user();device=self.provision(payer);electricity=self.payment(payer,device);ProviderFixture.records[electricity['provider_reference']]['customer']=record['customer']
  invoice={'subscription':ProviderFixture.platform_subscriptions[code],'customer':record['customer'],'plan':record['plan'],'transaction':{'reference':electricity['provider_reference']}}
  self.assertEqual(self.event('invoice.update',invoice).status_code,202)
  with self.app.app_context():process_due(20)
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'],before)
  self.assertEqual(self.signed_webhook(electricity).status_code,200);self.drain();self.attest(payer,electricity)
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE provider_reference=:ref',ref=electricity['provider_reference']),0)
 def test_verified_payment_must_match_the_contract_plan_even_when_invoice_claims_otherwise(self):
  _,item=self.start();record,code=self.settle(item);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={})
  before=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until']
  reference='other-'+uuid.uuid4().hex;ProviderFixture.records[reference]={**record,'reference':reference,'plan':{'id':99999,'plan_code':'PLN_different'}}
  invoice={'subscription':ProviderFixture.platform_subscriptions[code],'customer':record['customer'],'plan':record['plan'],'transaction':{'reference':reference}}
  self.assertEqual(self.event('invoice.update',invoice).status_code,202)
  with self.app.app_context():process_due(20)
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'],before)
 def test_missed_renewal_webhooks_recover_across_durable_pages_and_duplicate_rescans(self):
  _,item=self.start();record,code=self.settle(item);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner));self.client.post('/api/v1/users/me/subscription/refresh',headers=self.headers(self.owner),json={})
  for index in range(7):
   reference='missed-'+uuid.uuid4().hex;ProviderFixture.records[reference]={**record,'reference':reference,'id':5000+index,'created_at':datetime.now(timezone.utc).isoformat()}
  # A successful unrelated plan for the same customer must not become paid time.
  other='other-'+uuid.uuid4().hex;ProviderFixture.records[other]={**record,'reference':other,'created_at':datetime.now(timezone.utc).isoformat(),'plan':'PLN_different'}
  with self.app.app_context():
   recover_payments(self.owner['id'])
   with transaction() as c:self.assertEqual(one(c,'SELECT scan_page FROM platform_accounts WHERE user_id=:uid',uid=self.owner['id'])['scan_page'],2)
   recover_payments(self.owner['id']);recover_payments(self.owner['id']);recover_payments(self.owner['id'])
   with transaction() as c:
    self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE user_id=:uid',uid=self.owner['id']),8)
    self.assertEqual(one(c,'SELECT scan_page FROM platform_accounts WHERE user_id=:uid',uid=self.owner['id'])['scan_page'],1)
    self.assertEqual(one(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=self.device['wallet']['id'])['available_mwh'],0)

 def test_charge_history_is_private_stably_paged_and_unknown_paid_date_is_not_invented(self):
  _,item=self.start();record,code=self.settle(item);record['paid_at']=None;self.client.get('/api/v1/users/me/subscription/checkouts/'+str(item['id']),headers=self.headers(self.owner))
  path='/api/v1/users/me/subscription/charges';history=self.client.get(path,headers=self.headers(self.owner));self.assertEqual(history.status_code,200,history.json);self.assertEqual(len(history.json['items']),1);self.assertIsNone(history.json['items'][0]['paid_at'])
  other=self.user();self.assertEqual(self.client.get(path,headers=self.headers(other)).json['items'],[]);self.assertEqual(self.client.get(path+'?before='+item['provider_reference'],headers=self.headers(other)).status_code,404)
  for index in range(22):
   reference='history-'+uuid.uuid4().hex;ProviderFixture.records[reference]={**record,'reference':reference}
   with self.app.app_context():
    from app.platform_billing import apply_charge
    with transaction() as c:quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id',id=item['quote_id'])
    apply_charge(self.owner['id'],quote,reference,ProviderFixture.records[reference])
  first=self.client.get(path,headers=self.headers(self.owner)).json;second=self.client.get(path+'?before='+first['next_cursor'],headers=self.headers(self.owner)).json
  self.assertEqual(len(first['items']),20);self.assertEqual(len(second['items']),3);self.assertIsNone(second['next_cursor']);self.assertFalse(set(x['provider_reference'] for x in first['items'])&set(x['provider_reference'] for x in second['items']))

 def test_late_failed_checkout_cannot_replace_another_paid_subscription(self):
  _,old=self.start();ProviderFixture.records[old['provider_reference']]['status']='failed'
  failed=self.client.get('/api/v1/users/me/subscription/checkouts/'+str(old['id']),headers=self.headers(self.owner));self.assertEqual(failed.json['state'],'failed')
  _,current=self.start();self.settle(current);self.client.get('/api/v1/users/me/subscription/checkouts/'+str(current['id']),headers=self.headers(self.owner))
  before=self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'];self.settle(old)
  late=self.client.get('/api/v1/users/me/subscription/checkouts/'+str(old['id']),headers=self.headers(self.owner));self.assertEqual(late.json['state'],'needs_review');self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'],before)
  self.assertEqual(self.event('charge.success',ProviderFixture.records[old['provider_reference']]).status_code,202)
  with self.app.app_context():process_due(20)
  self.assertEqual(self.client.get('/api/v1/users/me/subscription',headers=self.headers(self.owner)).json['paid_until'],before)
  with self.app.app_context(),transaction() as c:
   self.assertEqual(str(one(c,'SELECT checkout_id FROM platform_accounts WHERE user_id=:uid',uid=self.owner['id'])['checkout_id']),str(current['id']))
   self.assertEqual(scalar(c,'SELECT count(*) FROM platform_charges WHERE user_id=:uid',uid=self.owner['id']),1)

for name in dir(SubscriptionQuotes):
 if name.startswith('test_') and name not in PlatformBilling.__dict__:setattr(PlatformBilling,name,None)
del SubscriptionQuotes
