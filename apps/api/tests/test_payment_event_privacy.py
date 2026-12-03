"""Actual payment flow retains verified facts/hash, not reusable authorization/contact data."""
import hashlib,hmac,json,uuid,pathlib
from test_api import LiveIntegration
from app.db import transaction,one,query,json_text
class PaymentEventPrivacy(LiveIntegration):
 def signed(self,payload):
  raw=json.dumps(payload,separators=(',',':')).encode();signature=hmac.new(self.settings['PAYSTACK_SECRET_KEY'].encode(),raw,hashlib.sha512).hexdigest()
  return self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'x-paystack-signature':signature}),hashlib.sha256(raw).hexdigest()
 def test_success_keeps_digest_and_verified_amount_without_reusable_authorization(self):
  user=self.user();device=self.provision(user);payment=self.payment(user,device)
  payload={'event':'charge.success','data':{'reference':payment['provider_reference'],'authorization':{'authorization_code':'AUTH_private_QA_marker','signature':'QA_private_card_marker'},'customer':{'email':'do-not-store-contact@example.test'},'custom_fields':[{'value':'do-not-store-other-contact'}]}}
  response,digest=self.signed(payload);self.assertEqual(response.status_code,200,response.json)
  with self.app.app_context(),transaction() as c:
   record=one(c,"SELECT * FROM provider_events WHERE provider='paystack' AND reference=:ref",ref=payment['provider_reference'])
   self.assertEqual(record['body_hash'],digest);self.assertEqual(record['payload']['data'],{'reference':payment['provider_reference'],'amount':payment['amount_kobo'],'currency':'NGN','status':'success'})
   text=json.dumps(record['payload'])
   for private in ['AUTH_private_QA_marker','QA_private_card_marker','do-not-store-contact','do-not-store-other-contact']:self.assertNotIn(private,text)
  repeated,_=self.signed(payload);self.assertEqual(repeated.json['status'],'already_processed')
  self.drain();self.attest(user,payment)
  with self.app.app_context(),transaction() as c:self.assertEqual(one(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=device['wallet']['id'])['available_mwh'],5000000)
 def test_signed_malformed_structures_return_validation_errors(self):
  for payload in [[],None,{'event':'charge.success','data':None},{'event':'charge.success','data':[]}]:
   response,_=self.signed(payload);self.assertEqual(response.status_code,400,response.json)
 def test_database_allowlist_protects_against_older_raw_payload_writers(self):
  reference='qa-legacy-'+uuid.uuid4().hex;payload={'event':'charge.success','authorization':'AUTH_must_not_persist','data':{'reference':reference,'amount':100,'currency':'NGN','status':'success','authorization':{'authorization_code':'AUTH_must_not_persist'},'customer':{'email':'must-not-persist@example.test'}}}
  with self.app.app_context(),transaction() as c:
   query(c,"INSERT INTO provider_events(provider,reference,kind,body_hash,payload) VALUES('paystack',:ref,'charge.success',:hash,CAST(:payload AS jsonb))",ref=reference,hash='a'*64,payload=json_text(payload))
   stored=one(c,"SELECT payload,body_hash FROM provider_events WHERE provider='paystack' AND reference=:ref",ref=reference)
   self.assertEqual(stored['body_hash'],'a'*64);self.assertNotIn('AUTH_must_not_persist',str(stored));self.assertNotIn('must-not-persist@example.test',str(stored));self.assertEqual(stored['payload']['data']['amount'],100)
   query(c,"UPDATE provider_events SET payload=CAST(:payload AS jsonb) WHERE provider='paystack' AND reference=:ref",ref=reference,payload=json_text(payload))
   self.assertNotIn('AUTH_must_not_persist',str(one(c,"SELECT payload FROM provider_events WHERE provider='paystack' AND reference=:ref",ref=reference)))
 def test_historical_cleanup_preserves_hash_and_financial_rows(self):
  # Temporary legacy-shaped tables exercise the actual migration without
  # disabling any public trigger or modifying the application's real ledgers.
  source=(pathlib.Path(__file__).resolve().parents[3]/'database/migrations/049_minimise_payment_event_data.sql').read_text();reference='legacy-qa';pid=str(uuid.uuid4())
  with self.app.app_context(),transaction() as c:
   query(c,'CREATE TEMP TABLE provider_events(provider text,reference text,kind text,body_hash text,payload jsonb) ON COMMIT DROP')
   query(c,'CREATE TEMP TABLE payments(id uuid,provider_reference text,amount_kobo bigint) ON COMMIT DROP')
   query(c,'CREATE TEMP TABLE audit_log(action text,target_id uuid,metadata jsonb) ON COMMIT DROP')
   query(c,"INSERT INTO payments VALUES(CAST(:id AS uuid),:ref,50000)",id=pid,ref=reference)
   query(c,"INSERT INTO provider_events VALUES('paystack',:ref,'charge.success',:hash,CAST(:payload AS jsonb))",ref=reference,hash='b'*64,payload=json_text({'data':{'authorization':{'authorization_code':'AUTH_legacy_marker'},'customer':{'email':'legacy-private@example.test'}}}))
   query(c,source)
   record=one(c,'SELECT body_hash,payload FROM provider_events');self.assertEqual(record['body_hash'],'b'*64);self.assertNotIn('AUTH_legacy_marker',str(record));self.assertNotIn('legacy-private',str(record));self.assertEqual(record['payload']['data']['reference'],reference)
   self.assertEqual(one(c,'SELECT amount_kobo FROM payments')['amount_kobo'],50000)
   evidence=one(c,'SELECT target_id,metadata FROM audit_log');self.assertEqual(str(evidence['target_id']),pid);self.assertEqual(evidence['metadata']['original_body_sha256'],'b'*64)
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(PaymentEventPrivacy,name,None)
del LiveIntegration
