"""Integration tests: actual PostgreSQL and GoTrue. Test-only HTTP fixtures exercise provider contracts.
No application endpoint contains a test-mode success provider. Set SMARTCLAMP_QA_CONFIG to an
isolated qa_services.py config; absence is explicitly skipped, not a readiness pass.
"""
import sys,pathlib,json,os,uuid,hashlib,hmac,threading,unittest,secrets
from urllib.parse import parse_qs
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from app import create_app
from app.protocol import sign,canonical
from app.db import transaction,one,query,scalar,rows
from app.work import run_once
from cryptography.fernet import Fernet

class ProviderFixture(BaseHTTPRequestHandler):
    plan_records={};plan_requests=[];plan_callback=None;platform_subscriptions={};platform_initializations=[];platform_portal_mode="valid"
    """Only in tests; never import this from runtime code."""
    records={};vends=0;vend_requests=[];token=None;sms_requests=[];sms_mode="accepted";vend_records={};vend_units=None;omit_token=False;key_changes={};init_mode="success";initializations=0
    def log_message(self,*args):pass
    def send(self,data,code=200):
        content=json.dumps(data).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
    def do_POST(self):
        raw=self.rfile.read(int(self.headers.get('Content-Length','0')))
        if self.path.startswith('/push/'):
            type(self).push_requests.append({'raw':raw,'authorization':self.headers.get('Authorization')})
            if self.push_mode=='unknown':self.close_connection=True;return
            return self.send({},410 if self.push_mode=='expired' else 201)
        if self.path=='/messaging':
            d={k:v[0] for k,v in parse_qs(raw.decode()).items()};type(self).sms_requests.append(d)
            if self.sms_mode=='unknown':self.close_connection=True;return
            return self.send({'SMSMessageData':{'Recipients':[{'number':d['to'],'statusCode':101,'messageId':'test-sms-'+str(len(self.sms_requests))}]}})
        d=json.loads(raw or b'{}')
        if self.path.startswith('/onesignal?'):
            key=d.get('idempotency_key');type(self).onesignal_requests.append(d)
            if key not in self.onesignal_records:type(self).onesignal_records[key]={'body':d,'id':str(uuid.uuid4())}
            elif self.onesignal_records[key]['body']!=d:return self.send({},409)
            if self.onesignal_mode=='unknown':self.close_connection=True;return
            return self.send({'id':self.onesignal_records[key]['id'],'recipients':1})
        if self.path=='/emails':
            key=self.headers.get('Idempotency-Key');type(self).email_requests.append({'key':key,'body':d})
            prior=self.email_records.get(key)
            if prior and prior['body']!=d:return self.send({},409)
            if self.email_mode=='rejected':return self.send({},422)
            if not prior:type(self).email_records[key]={'body':d,'id':str(uuid.uuid4())}
            callback=getattr(type(self),'email_callback',None)
            if callback:callback(d,self.email_records[key]['id'])
            if self.email_mode=='unknown':self.close_connection=True;return
            return self.send({'id':self.email_records[key]['id']})
        if self.path=='/_qa/joint/complete':
            callback=getattr(type(self),'joint_callback',None)
            if not callback:return self.send({},404)
            result=callback(d.get('payment_id'));return self.send({'completed':result},200 if result else 404)
        if self.path=='/_qa/platform/settle':
            intent=next((entry for entry in self.platform_initializations if entry.get('metadata',{}).get('platform_checkout_id')==d.get('checkout_id')),None)
            if not intent:return self.send({},404)
            record=self.records[intent['reference']];record.update(status='success',paid_at=datetime.now(timezone.utc).isoformat(),id=10000+len(self.records))
            code='SUB_qa'+hashlib.sha256(intent['reference'].encode()).hexdigest()[:20]
            self.platform_subscriptions[code]={'subscription_code':code,'customer':dict(record['customer']),'plan':dict(record['plan']),'amount':record['amount'],'status':'active','createdAt':datetime.now(timezone.utc).isoformat(),'next_payment_date':(datetime.now(timezone.utc)+timedelta(days=30)).isoformat()}
            return self.send({'subscription_code':code})
        if self.path=='/_qa/platform/status':
            record=self.platform_subscriptions.get(d.get('subscription_code'))
            if not record or d.get('status') not in ('active','non-renewing','attention'):return self.send({},400)
            record['status']=d['status'];return self.send({'updated':True})
        if self.path=='/transaction/initialize':
            type(self).initializations+=1
            self.records[d['reference']]={'reference':d['reference'],'amount':d['amount'],'currency':'NGN','status':'pending' if self.init_mode=='pending' or d.get('plan') else 'success'}
            if d.get('plan'):
                type(self).platform_initializations.append(d)
                token=hashlib.sha256(d['email'].lower().encode()).hexdigest()[:12];plan=self.plan_records[d['plan']]
                self.records[d['reference']].update(customer={'id':int(token[:8],16)+1,'customer_code':'CUS_qa'+token,'email':d['email']},plan=dict(plan),created_at=datetime.now(timezone.utc).isoformat(),paid_at=None,authorization={'authorization_code':'AUTH_private_fixture_must_not_persist'})
            if self.init_mode=='disconnect':self.close_connection=True;return
            return self.send({'status':True,'data':{'reference':d['reference'],'authorization_url':'https://checkout.paystack.com/'+d['reference']}})
        if self.path=='/merchant-verify':return self.send({'code':'000','content':{'Customer_Name':'Private Example Person'}})
        if self.path in('/pay','/requery'):
            from decimal import Decimal
            type(self).vends+=1;type(self).vend_requests.append(d['request_id'])
            if self.path=='/pay':type(self).vend_records[d['request_id']]=d
            prior=self.vend_records[d['request_id']]
            response={'code':'000','content':{'transactions':{'status':'delivered'}},'requestId':d['request_id'],'amount':prior['amount'],'units':self.vend_units if self.vend_units is not None else str(Decimal(prior['amount'])/100)+' kWh'}
            if not self.omit_token:response['purchased_code']=self.token or str(int(hashlib.sha256(d['request_id'].encode()).hexdigest(),16)%(10**20)).zfill(20)
            response.update(self.key_changes)
            return self.send(response)
        self.send({},404)
    def do_GET(self):
        if self.path.startswith('/transaction?'):
            from urllib.parse import urlparse,parse_qs
            filters=parse_qs(urlparse(self.path).query);start=datetime.fromisoformat(filters['from'][0]);end=datetime.fromisoformat(filters['to'][0]);size=int(filters['perPage'][0]);page=int(filters['page'][0])
            records=[record for record in self.records.values() if str((record.get('customer') or {}).get('id'))==filters['customer'][0] and record.get('status')=='success' and record.get('created_at') and start<=datetime.fromisoformat(record['created_at'])<=end]
            records.sort(key=lambda record:(record['created_at'],record['reference']),reverse=True)
            return self.send({'status':True,'data':records[(page-1)*size:page*size]})
        if self.path.startswith('/subscription?'):
            from urllib.parse import urlparse,parse_qs
            filters=parse_qs(urlparse(self.path).query)
            return self.send({'status':True,'data':[record for record in self.platform_subscriptions.values() if str(record['customer']['id'])==filters.get('customer',[''])[0] and str(record['plan']['id'])==filters.get('plan',[''])[0]]})
        if self.path.startswith('/subscription/'):
            code=self.path.split('/')[2];record=self.platform_subscriptions.get(code)
            if not record:return self.send({},404)
            if self.path.endswith('/manage/link'):
                return self.send({'status':True,'data':{'link':('https://untrusted.example/' if self.platform_portal_mode=='invalid' else 'https://paystack.com/manage/subscriptions/'+code+'?subscription_token=PRIVATE_QA_PORTAL_TOKEN')}})
            return self.send({'status':True,'data':record})
        if self.path.startswith('/transaction/') and not self.path.startswith('/transaction/verify/'):
            record=next((item for item in self.records.values() if str(item.get('id'))==self.path.rsplit('/',1)[-1]),None)
            return self.send({'status':True,'data':record}) if record else self.send({},404)
        if self.path.startswith('/plan/'):
            type(self).plan_requests.append(self.path)
            callback=type(self).plan_callback
            if callback:callback()
            record=self.plan_records.get(self.path.rsplit('/',1)[-1])
            return self.send({'status':True,'data':record},200) if record else self.send({},404)
        ref=self.path.rsplit('/',1)[-1]
        if ref in self.records:return self.send({'status':True,'data':self.records[ref]})
        self.send({},404)

class LiveIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=os.environ.get('SMARTCLAMP_QA_CONFIG')
        if not path:raise unittest.SkipTest('SMARTCLAMP_QA_CONFIG required: real database/auth integration was not run')
        q=json.loads(pathlib.Path(path).read_text())
        if not q['name'].startswith('smartclamp-qa-'):raise RuntimeError('Refusing a non-QA target')
        cls.qa=q;cls.key=Fernet.generate_key();cls.http=ThreadingHTTPServer(('127.0.0.1',0),ProviderFixture);cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start();provider='http://127.0.0.1:'+str(cls.http.server_port)
        cls.settings={'TESTING':True,'DATABASE_URL':f"postgresql://postgres:{q['password']}@127.0.0.1:{q['port']}/smartclamp",'SUPABASE_AUTH_URL':f"http://127.0.0.1:{q.get('auth_port',15433)}",'SUPABASE_ANON_KEY':q['anon_key'],'DEVICE_HMAC_ENCRYPTION_KEY':cls.key.decode(),'PAYSTACK_API_URL':provider,'VTPASS_API_URL':provider,'PAYSTACK_SECRET_KEY':'test-fixture-not-a-merchant-key','VTPASS_API_KEY':'test-only','VTPASS_SECRET_KEY':'test-only','VTPASS_ELECTRICITY_SERVICE_ID':'test-electricity','APP_ORIGIN':'http://localhost:3000','PAYMENT_FEE_BPS':'0','PAYMENT_FIXED_FEE_KOBO':'0','PLATFORM_MARKUP_BPS':'0'}
        cls.settings['AUTH_RATE_LIMIT_SECRET']=secrets.token_hex(32)
        from app.auth_limits import GROUPS
        for name,network,contact in GROUPS.values():
            cls.settings['AUTH_RATE_'+name+'_NETWORK']='10000'
            if contact is not None:cls.settings['AUTH_RATE_'+name+'_CONTACT']='10000'
        cls.app=create_app(cls.settings)
    @classmethod
    def tearDownClass(cls):cls.http.shutdown();cls.http.server_close();cls.app.db_engine.dispose()
    def setUp(self):
        self.client=self.app.test_client();self.users=[];ProviderFixture.token=None;ProviderFixture.vend_units=None;ProviderFixture.omit_token=False;ProviderFixture.key_changes={};ProviderFixture.init_mode="success"
        ProviderFixture.plan_records={};ProviderFixture.plan_requests=[];ProviderFixture.plan_callback=None;ProviderFixture.platform_subscriptions={};ProviderFixture.platform_initializations=[];ProviderFixture.platform_portal_mode="valid"
        ProviderFixture.push_requests=[];ProviderFixture.push_mode='accepted'
        ProviderFixture.email_requests=[];ProviderFixture.email_records={};ProviderFixture.email_mode='accepted';ProviderFixture.email_callback=None
        ProviderFixture.onesignal_requests=[];ProviderFixture.onesignal_records={};ProviderFixture.onesignal_mode='accepted'
    def user(self,role='tenant'):
        phone='+1555'+str(secrets.randbelow(9000000)+1000000);pwd='A-real-QA-password-42'
        from app.live_auth import legal_versions
        with self.app.app_context():consent={'accepted_terms':True,**legal_versions()}
        r=self.client.post('/api/v1/auth/signup',json={'phone':phone,'password':pwd,'full_name':'Integration test account','role':role,**consent})
        self.assertEqual(r.status_code,200,r.json)
        u={'id':r.json['user_id'],'token':r.json['access_token'],'phone':phone,'password':pwd,'role':role};self.users.append(u);return u
    def headers(self,u,key=None):return {'Authorization':'Bearer '+u['token'],'Idempotency-Key':key or str(uuid.uuid4())}
    def provision(self,u,profile='house_full'):
        did=str(uuid.uuid4());telemetry=secrets.token_bytes(32);command=secrets.token_bytes(32);meter=str(uuid.uuid4());rate='qa-'+uuid.uuid4().hex
        with self.app.app_context(),transaction() as c:
            query(c,"INSERT INTO linked_meters(id,owner_id,meter_number,disco_name,provider,status) VALUES(:id,:uid,:number,'test-electricity','vtpass','pending')",id=meter,uid=u['id'],number='00'+str(secrets.randbelow(1000000000)).zfill(9))
            query(c,"INSERT INTO devices(id,profile,capabilities,owner_id,linked_meter_id,install_state,calibration_status,last_seen_at) VALUES(:id,:profile,ARRAY['metering','relay'],:uid,:meter,'commissioned','qualified',now())",id=did,profile=profile,uid=u['id'],meter=meter)
            for direction,key in [('telemetry',telemetry),('command',command)]:query(c,'INSERT INTO private.device_credentials(device_id,key_epoch,direction,encrypted_secret) VALUES(:id,1,:direction,:secret)',id=did,direction=direction,secret=Fernet(self.key).encrypt(key).decode())
            query(c,'INSERT INTO tariffs(provider,version,effective_from,day_rate_kobo_per_kwh) VALUES(\'qa-provider\',:version,now(),10000)',version=rate)
            w=one(c,'INSERT INTO wallets(device_id,tariff_version) VALUES(:id,:rate) RETURNING *',id=did,rate=rate)
        return {'id':did,'key':telemetry,'command_key':command,'boot':secrets.token_hex(16),'seq':0,'wallet':dict(w)}
    def envelope(self,d,kind='telemetry',**extra):
        d['seq']+=1;p={'kind':kind,'device_id':d['id'],'key_epoch':1,'boot_id':d['boot'],'seq':d['seq'],'uptime_ms':d['seq']*1000,'config_epoch':1,'occurred_at_ms':int(datetime.now(timezone.utc).timestamp()*1000),'clock_quality':'trusted','role':'house_full','quality':'valid','metrics':{'voltage_mv':230000,'current_ma':5000,'real_power_mw':1150000,'import_mwh':0,'export_mwh':0}}
        p.update(extra);return sign(p,d['key'])
    def drain(self):
        with self.app.app_context():
            for i in range(100):
                if not run_once():return
        self.fail('Outbox did not drain')
    def payment(self,u,d):
        q=self.client.post('/api/v1/payments/quotes',json={'destination_token':d['wallet']['payment_token'],'amount_kobo':50000,'utility_type':'electricity'},headers=self.headers(u));self.assertEqual(q.status_code,201,q.json)
        check=self.client.post('/api/v1/payments/checkout',json={'quote_id':q.json['id'],'payer_email':'qa@example.test','return_path':'/payments/return'},headers=self.headers(u));self.assertEqual(check.status_code,202,check.json)
        with self.app.app_context(),transaction() as c:p=one(c,'SELECT * FROM payments WHERE id=:id',id=check.json['id'])
        return dict(p)
    def signed_webhook(self,p,amount=None):
        raw=json.dumps({'event':'charge.success','data':{'reference':p['provider_reference']}}).encode();sig=hmac.new(self.settings['PAYSTACK_SECRET_KEY'].encode(),raw,hashlib.sha512).hexdigest()
        return self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'x-paystack-signature':sig})
    def attest(self,u,p):
        result=self.client.post('/api/v1/payments/'+str(p['id'])+'/confirm-meter-entry',json={'confirmed':True},headers=self.headers(u))
        self.assertEqual(result.status_code,200,result.json)
    def test_uncertain_clock_keeps_trends_and_voltage_advisories_unverified(self):
        owner=self.user('homeowner');dev=self.provision(owner)
        settings={'VOLTAGE_WARNING_LOW_MV':'180000','VOLTAGE_WARNING_HIGH_MV':'250000'};previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            event=self.envelope(dev,clock_quality='estimated',metrics={'voltage_mv':165000,'current_ma':1200,'real_power_mw':188100,'import_mwh':0,'export_mwh':0})
            self.assertEqual(self.client.post('/api/v1/device/events',json=event).status_code,200)
            response=self.client.get('/api/v1/dashboard/homeowner',headers=self.headers(owner));self.assertEqual(response.status_code,200,response.json);payload=response.json
            self.assertEqual(payload['devices'][0]['electrical']['clock_quality'],'estimated');self.assertEqual(payload['devices'][0]['electrical']['voltage_status'],'unknown')
            self.assertIsNone(payload['electrical_history'][0]['voltage']);self.assertIsNone(payload['electrical_history'][0]['current']);self.assertIsNone(payload['electrical_history'][0]['power'])
        finally:self.app.config.update(previous)

    def test_electrical_projection_reports_units_and_only_fresh_voltage_advisories(self):
        owner=self.user('homeowner');dev=self.provision(owner)
        settings={'VOLTAGE_WARNING_LOW_MV':'180000','VOLTAGE_WARNING_HIGH_MV':'250000'};previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            for i,voltage in enumerate((165000,270000)):
                event=self.envelope(dev,occurred_at_ms=int(datetime.now(timezone.utc).timestamp()*1000)-3000+i*1000,metrics={'voltage_mv':voltage,'current_ma':1200,'real_power_mw':188100,'import_mwh':0,'export_mwh':0})
                self.assertEqual(self.client.post('/api/v1/device/events',json=event).status_code,200)
                response=self.client.get('/api/v1/dashboard/homeowner',headers=self.headers(owner));self.assertEqual(response.status_code,200,response.json);electrical=response.json['devices'][0]['electrical'];self.assertEqual(electrical['voltage_v'],voltage/1000);self.assertEqual(electrical['current_a'],1.2);self.assertEqual(electrical['voltage_status'],'low' if i==0 else 'high');self.assertTrue(electrical['advisory_only'])
            from unittest.mock import patch
            class FutureClock(datetime):
                @classmethod
                def now(cls,tz=None):return datetime.now(tz)+timedelta(minutes=10)
            with patch('app.live_resources.datetime',FutureClock):
                response=self.client.get('/api/v1/dashboard/homeowner',headers=self.headers(owner));self.assertEqual(response.json['devices'][0]['electrical']['voltage_status'],'unknown')
        finally:self.app.config.update(previous)

    def test_svix_official_signature_vector_and_replay_window(self):
        from app.email_receipts import verify
        from app.db import DomainError
        raw=b'{"event_type":"ping","data":{"success":true}}'
        headers={'svix-id':'msg_loFOjxBNrRLzqYUf','svix-timestamp':'1731705121','svix-signature':'v1,rAvfW3dJ/X/qxhsaXPOyyCGmRKsaKWcsNccKXlIktD0='}
        secret='whsec_plJ3nmyCDGBKInavdOK15jsl'
        self.assertEqual(verify(raw,headers,secret,now=1731705121),headers['svix-id'])
        for modified,now in ((raw+b' ',1731705121),(raw,1731705422),(raw,1731704820)):
            with self.assertRaises(DomainError):verify(modified,headers,secret,now=now)
        headers['svix-signature']='v2,unsupported '+headers['svix-signature']
        self.assertEqual(verify(raw,headers,secret,now=1731705121),headers['svix-id'])

    def test_signed_email_feedback_recovers_unknown_and_suppresses_bounces(self):
        from app.db import DomainError
        import base64,time
        from app.email_delivery import process_email
        from app.work import notify
        user=self.user('homeowner');email='receipts-'+uuid.uuid4().hex+'@example.test';secret=secrets.token_bytes(32)
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'QA <notice@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'receipts-fixture','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails','RESEND_WEBHOOK_SECRET':'whsec_'+base64.b64encode(secret).decode(),'EMAIL_QUOTA_TEST_SCOPE':'qa-'+uuid.uuid4().hex}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        def event(kind,ref,tag,event_id=None,to=None,stamp=None,created=None):
            payload={'type':kind,'created_at':created or datetime.now(timezone.utc).isoformat(),'data':{'email_id':ref,'to':[to or email],'tags':{'smartclamp_dispatch':tag} if tag else {}}}
            raw=json.dumps(payload,separators=(',',':')).encode();eid=event_id or 'msg_'+uuid.uuid4().hex;ts=str(stamp or int(time.time()));sig=base64.b64encode(hmac.new(secret,(eid+'.'+ts+'.').encode()+raw,hashlib.sha256).digest()).decode()
            return raw,{'svix-id':eid,'svix-timestamp':ts,'svix-signature':'v1,'+sig,'Content-Type':'application/json'}
        try:
            with self.app.app_context(),transaction() as c:
                query(c,'UPDATE profiles SET email=:email WHERE id=:id',id=user['id'],email=email)
                query(c,'INSERT INTO user_preferences(user_id,value) VALUES(:uid,CAST(:value AS jsonb))',uid=user['id'],value=json.dumps({'email_enabled':True}))
                key=uuid.uuid4().hex;notify(c,user['id'],'service.notice','Receipt fixture',key,channels=['email']);nid=scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='email:'+key)
            ProviderFixture.email_mode='unknown'
            with self.app.app_context(),self.assertRaises(DomainError):process_email(nid)
            record=next(iter(ProviderFixture.email_records.values()));ref=record['id'];tag=record['body']['tags'][0]['value']
            raw,h=event('email.delivered',ref,tag)
            self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=raw+b' ',headers=h).status_code,401)
            stale,sh=event('email.delivered',ref,tag,stamp=int(time.time())-301)
            self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=stale,headers=sh).status_code,401)
            wrong,wh=event('email.delivered',ref,tag,to='someone-else@example.test');self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=wrong,headers=wh).status_code,200)
            with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=nid),'unknown')
            self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=raw,headers=h).status_code,200)
            self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=raw,headers=h).json['status'],'already_recorded')
            changed,ch=event('email.bounced',ref,tag,event_id=h['svix-id']);self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=changed,headers=ch).status_code,409)
            for kind in ('email.sent','email.bounced','email.delivered','email.complained'):
                body,headers=event(kind,ref,tag);self.assertEqual(self.client.post('/api/v1/webhooks/resend',data=body,headers=headers).status_code,200)
            with self.app.app_context(),transaction() as c:
                self.assertEqual(scalar(c,'SELECT delivery_state FROM email_dispatches WHERE notification_id=:id',id=nid),'complained')
                self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=nid),'provider_accepted')
                key=uuid.uuid4().hex;notify(c,user['id'],'service.notice','Do not send to a suppressed address.',key,channels=['email'])
                failed=one(c,'SELECT status,last_error FROM notifications WHERE dedupe_key=:key',key='email:'+key);self.assertEqual(failed['last_error'],'recipient_suppressed');self.assertEqual(failed['status'],'failed')
            with self.app.app_context():process_email(nid)
            self.assertEqual(len(ProviderFixture.email_requests),1)
            ops=self.promote(self.user(),'internal_ops');review=self.client.get('/api/v1/ops/summary',headers=self.headers(ops));self.assertEqual(review.status_code,200);self.assertIn(str(nid),[r['id'] for r in review.json['notification_delivery_issues'] if r['delivery_state']=='complained']);self.assertIn('recipient_mismatch',[r['disposition'] for r in review.json['email_feedback_review']]);self.assertNotIn(email,json.dumps(review.json))
        finally:self.app.config.update(previous)

    def test_email_callback_before_http_result_and_untagged_reconciliation(self):
        import base64,time
        from app.email_delivery import process_email
        from app.work import notify
        user=self.user('homeowner');email='race-'+uuid.uuid4().hex+'@example.test';secret=secrets.token_bytes(32)
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'QA <notice@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'race-fixture','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails','RESEND_WEBHOOK_SECRET':'whsec_'+base64.b64encode(secret).decode(),'EMAIL_QUOTA_TEST_SCOPE':'qa-'+uuid.uuid4().hex}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            with self.app.app_context(),transaction() as c:
                query(c,'UPDATE profiles SET email=:email WHERE id=:id',id=user['id'],email=email)
                query(c,'INSERT INTO user_preferences(user_id,value) VALUES(:uid,CAST(:value AS jsonb))',uid=user['id'],value=json.dumps({'email_enabled':True}))
            for tagged in (True,False):
                codes=[]
                def callback(payload,ref):
                    raw=json.dumps({'type':'email.delivered','created_at':datetime.now(timezone.utc).isoformat(),'data':{'email_id':ref,'to':[email],'tags':{'smartclamp_dispatch':payload['tags'][0]['value']} if tagged else {}}}).encode()
                    eid='msg_'+uuid.uuid4().hex;ts=str(int(time.time()));sig=base64.b64encode(hmac.new(secret,(eid+'.'+ts+'.').encode()+raw,hashlib.sha256).digest()).decode()
                    codes.append(self.app.test_client().post('/api/v1/webhooks/resend',data=raw,headers={'Content-Type':'application/json','svix-id':eid,'svix-timestamp':ts,'svix-signature':'v1,'+sig}).status_code)
                ProviderFixture.email_callback=callback;ProviderFixture.email_mode='unknown' if tagged else 'accepted'
                with self.app.app_context(),transaction() as c:
                    key=uuid.uuid4().hex;notify(c,user['id'],'service.notice','Race recovery fixture',key,channels=['email']);nid=scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='email:'+key)
                with self.app.app_context():process_email(nid)
                self.assertEqual(codes,[200])
                with self.app.app_context(),transaction() as c:
                    self.assertEqual(scalar(c,'SELECT delivery_state FROM email_dispatches WHERE notification_id=:id',id=nid),'delivered')
                    self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=nid),'provider_accepted')
                before=len(ProviderFixture.email_requests)
                with self.app.app_context():process_email(nid)
                self.assertEqual(len(ProviderFixture.email_requests),before)
        finally:ProviderFixture.email_callback=None;self.app.config.update(previous)

    def test_staff_email_uses_frozen_request_and_same_idempotency_key_after_lost_response(self):
        from app.live_auth import legal_versions
        from app.providers import auth_request
        from app.email_delivery import process_email
        with self.app.app_context():
            if not (auth_request('settings').get('external') or {}).get('email'):self.skipTest('Requires isolated email-enabled GoTrue')
            versions=legal_versions()
        body={'email':'notice-'+uuid.uuid4().hex+'@example.test','password':'QA-email-password-42','role':'homeowner','full_name':'Email notice QA','accepted_terms':True,**versions}
        created=self.client.post('/api/v1/auth/signup',json=body);self.assertEqual(created.status_code,200,created.json)
        user={'id':created.json['user_id'],'token':created.json['access_token']};dev=self.provision(user);ops=self.promote(self.user('homeowner'),'internal_ops')
        self.assertEqual(self.client.patch('/api/v1/users/me/preferences',json={'email_enabled':True},headers=self.headers(user)).status_code,200)
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'SmartClamp QA <notices@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'fixture-email-key','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails'}
        previous={key:self.app.config.get(key) for key in settings};self.app.config.update(settings)
        try:
            p=self.client.post('/api/v1/communications/previews',json={'title':'QA account update','message':'Review the saved account observation securely.','device_ids':[dev['id']],'channels':['in_app','email']},headers=self.headers(ops));self.assertEqual(p.status_code,201,p.json);self.assertEqual(p.json['email_recipients'],1)
            sent=self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops));self.assertEqual(sent.status_code,201,sent.json)
            ProviderFixture.email_mode='unknown';self.drain();self.assertEqual(len(ProviderFixture.email_requests),1)
            with self.app.app_context(),transaction() as c:
                email=one(c,"SELECT * FROM notifications WHERE recipient_id=:id AND channel='email'",id=user['id']);self.assertEqual(email['status'],'unknown')
                frozen=one(c,'SELECT encrypted_request FROM email_dispatches WHERE notification_id=:id',id=email['id']);self.assertNotIn(body['email'],frozen['encrypted_request'])
                query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='email_queued' AND aggregate_id=:id",id=email['id'])
            # Sender configuration changes cannot change the already submitted body.
            self.app.config['EMAIL_FROM']='Changed sender <changed@example.test>';ProviderFixture.email_mode='accepted';self.drain()
            self.assertEqual(len(ProviderFixture.email_records),1);self.assertEqual(len(ProviderFixture.email_requests),2);self.assertEqual(ProviderFixture.email_requests[0],ProviderFixture.email_requests[1])
            with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=email['id']),'provider_accepted')
            with self.app.app_context():process_email(email['id'])
            self.assertEqual(len(ProviderFixture.email_requests),2)
            self.app.config['EMAIL_FROM']='bad\nheader@example.test'
            from app.work import notify
            with self.app.app_context(),transaction() as c:
                dedupe=uuid.uuid4().hex;notify(c,user['id'],'service.notice','Configuration failure must preserve the in-app record.',dedupe,channels=['email'])
                self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE dedupe_key=:key',key=dedupe),'delivered')
                failed=one(c,'SELECT status,last_error FROM notifications WHERE dedupe_key=:key',key='email:'+dedupe);self.assertEqual(failed['status'],'failed');self.assertEqual(failed['last_error'],'email_configuration_invalid')
        finally:self.app.config.update(previous)

    def test_uncertain_email_stops_on_optout_changed_credentials_or_expired_window(self):
        from app.live_auth import legal_versions
        from app.providers import auth_request
        from app.work import notify
        from app.email_delivery import process_email
        from unittest.mock import patch
        with self.app.app_context():
            if not (auth_request('settings').get('external') or {}).get('email'):self.skipTest('Requires isolated email-enabled GoTrue')
            versions=legal_versions()
        created=self.client.post('/api/v1/auth/signup',json={'email':'expiry-'+uuid.uuid4().hex+'@example.test','password':'QA-email-password-42','role':'homeowner','full_name':'Email expiry QA','accepted_terms':True,**versions})
        self.assertEqual(created.status_code,200,created.json);uid=created.json['user_id'];user={'id':uid,'token':created.json['access_token']}
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'QA <notice@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'fixture-original','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails'}
        previous={key:self.app.config.get(key) for key in settings};self.app.config.update(settings)
        try:
            for mode in ('expired','credentials','optout'):
                self.client.patch('/api/v1/users/me/preferences',json={'email_enabled':True},headers=self.headers(user));ProviderFixture.email_mode='unknown';self.app.config['RESEND_API_KEY']='fixture-original'
                with self.app.app_context(),transaction() as c:
                    dedupe=uuid.uuid4().hex;notify(c,uid,'service.notice','QA uncertain send '+mode,dedupe,channels=['email'])
                    nid=scalar(c,"SELECT id FROM notifications WHERE dedupe_key=:key",key='email:'+dedupe)
                self.drain();before=len(ProviderFixture.email_requests)
                if mode=='credentials':self.app.config['RESEND_API_KEY']='different-provider-key'
                if mode=='optout':self.client.patch('/api/v1/users/me/preferences',json={'email_enabled':False},headers=self.headers(user))
                later=datetime.now(timezone.utc)+timedelta(hours=24)
                class Clock:
                    @staticmethod
                    def now(tz):return later
                with self.app.app_context():
                    if mode=='expired':
                        with patch('app.email_delivery.datetime',Clock):process_email(nid)
                    else:process_email(nid)
                self.assertEqual(len(ProviderFixture.email_requests),before)
                with self.app.app_context(),transaction() as c:
                    row=one(c,'SELECT status,last_error FROM notifications WHERE id=:id',id=nid);self.assertEqual(row['status'],'unknown');self.assertEqual(row['last_error'],{'expired':'idempotency_window_expired','credentials':'provider_credentials_changed','optout':'recipient_opted_out'}[mode])
        finally:self.app.config.update(previous)

    def test_resend_100_daily_reservations_are_atomic_and_overflow_uses_onesignal(self):
        from app.work import notify
        from app.email_delivery import process_email
        from app.email_routing import quota_summary
        user=self.user('homeowner');email='qa-routing-'+uuid.uuid4().hex+'@example.test'
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'QA <notices@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'routing-resend-key','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails','ONESIGNAL_EMAIL_ENABLED':'true','ONESIGNAL_APP_ID':str(uuid.uuid4()),'ONESIGNAL_REST_API_KEY':'routing-onesignal-key','ONESIGNAL_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/onesignal','EMAIL_QUOTA_TEST_SCOPE':'qa-'+uuid.uuid4().hex}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            ids=[]
            with self.app.app_context(),transaction() as c:
                # Explicit account-contact test input; identity verification has separate GoTrue tests.
                query(c,'UPDATE profiles SET email=:email WHERE id=:id',id=user['id'],email=email)
                query(c,'INSERT INTO user_preferences(user_id,value) VALUES(:uid,CAST(:value AS jsonb))',uid=user['id'],value=json.dumps({'email_enabled':True}))
                for i in range(105):
                    dedupe=uuid.uuid4().hex;notify(c,user['id'],'service.notice','Quota routing account notice '+str(i),dedupe,channels=['email'])
                    ids.append(str(scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='email:'+dedupe)))
            def dispatch(nid):
                with self.app.app_context():process_email(nid)
            with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(dispatch,ids))
            with self.app.app_context(),transaction() as c:query(c,"UPDATE outbox SET status='done' WHERE event_type='email_queued' AND aggregate_id=ANY(CAST(:ids AS uuid[]))",ids=ids)
            self.assertEqual(len(ProviderFixture.email_records),100);self.assertEqual(len(ProviderFixture.onesignal_records),5)
            for payload in ProviderFixture.onesignal_requests:self.assertEqual(payload['email_to'],[email]);self.assertEqual(payload['target_channel'],'email')
            with self.app.app_context(),transaction() as c:
                summary=quota_summary(c,datetime.now(timezone.utc));self.assertEqual(summary['resend_day_reserved'],100);self.assertEqual(summary['resend_month_reserved'],100)
                self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:id AND channel='email' AND status='provider_accepted'",id=user['id']),105)
            for nid in ids:
                with self.app.app_context():process_email(nid)
            self.assertEqual(len(ProviderFixture.email_requests),100);self.assertEqual(len(ProviderFixture.onesignal_requests),5)
        finally:self.app.config.update(previous)

    def test_email_quota_utc_reset_month_limit_and_pinned_unknown_resend(self):
        from app.work import notify
        from app.email_delivery import process_email
        from app.email_routing import reserve_resend
        from unittest.mock import patch
        user=self.user('homeowner');scope='qa-'+uuid.uuid4().hex
        settings={'EMAIL_ENABLED':'true','EMAIL_FROM':'QA <notices@example.test>','EMAIL_ENCRYPTION_KEY':Fernet.generate_key().decode(),'RESEND_API_KEY':'pinned-resend-key','RESEND_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/emails','ONESIGNAL_EMAIL_ENABLED':'true','ONESIGNAL_APP_ID':str(uuid.uuid4()),'ONESIGNAL_REST_API_KEY':'pinned-onesignal-key','ONESIGNAL_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/onesignal','EMAIL_QUOTA_TEST_SCOPE':scope,'RESEND_DAILY_EMAIL_LIMIT':'1','RESEND_MONTHLY_EMAIL_LIMIT':'2'}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            with self.app.app_context(),transaction() as c:
                query(c,'UPDATE profiles SET email=:email WHERE id=:id',id=user['id'],email='qa-pin-'+uuid.uuid4().hex+'@example.test')
                query(c,'INSERT INTO user_preferences(user_id,value) VALUES(:uid,CAST(:value AS jsonb))',uid=user['id'],value=json.dumps({'email_enabled':True}))
                ids=[]
                for i in range(4):
                    dedupe=uuid.uuid4().hex;notify(c,user['id'],'service.notice','UTC window example '+str(i),dedupe,channels=['email']);ids.append(str(scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='email:'+dedupe)))
            base=datetime(2026,11,1,23,59,tzinfo=timezone.utc)
            class Clock:
                @staticmethod
                def now(tz):return base
            ProviderFixture.email_mode='unknown'
            from app.db import DomainError
            with self.app.app_context(),patch('app.email_delivery.datetime',Clock):
                with self.assertRaises(DomainError) as caught:process_email(ids[0])
                self.assertEqual(caught.exception.code,'email_retry_pending')
                process_email(ids[1])
            self.assertEqual(len(ProviderFixture.onesignal_records),1)
            ProviderFixture.email_mode='accepted'
            with self.app.app_context(),patch('app.email_delivery.datetime',Clock):process_email(ids[0])
            self.assertEqual(len(ProviderFixture.onesignal_records),1);self.assertEqual(len(ProviderFixture.email_records),1)
            with self.app.app_context(),transaction() as c:
                self.assertTrue(reserve_resend(c,ids[2],base+timedelta(minutes=2)))
                self.assertFalse(reserve_resend(c,ids[3],base+timedelta(days=2)))
                self.assertTrue(reserve_resend(c,ids[3],datetime(2026,12,1,tzinfo=timezone.utc)))
        finally:self.app.config.update(previous)

    def test_onesignal_push_opaque_identity_scope_and_idempotent_delivery(self):
        from app.work import notify
        from app.onesignal_push import process
        owner=self.user('homeowner');other=self.user('homeowner')
        settings={'ONESIGNAL_PUSH_ENABLED':'true','ONESIGNAL_APP_ID':str(uuid.uuid4()),'ONESIGNAL_REST_API_KEY':'qa-push-key','PUSH_ENCRYPTION_KEY':Fernet.generate_key().decode(),'ONESIGNAL_API_URL':'http://127.0.0.1:'+str(self.http.server_port)+'/onesignal'}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            meta=self.client.get('/api/v1/users/me/push-subscriptions',headers=self.headers(owner));self.assertEqual(meta.status_code,200);self.assertEqual(meta.json['provider'],'onesignal');self.assertNotIn('qa-push-key',json.dumps(meta.json))
            session=self.client.post('/api/v1/users/me/onesignal/session',json={'external_id':other['id']},headers=self.headers(owner));self.assertEqual(session.status_code,200,session.json);alias=session.json['external_alias'];registration=session.json['registration_id']
            self.assertTrue(len(alias)>=64 and owner['id'] not in alias and other['id'] not in alias)
            repeat=self.client.post('/api/v1/users/me/onesignal/session',json={'registration_id':registration},headers=self.headers(owner));self.assertTrue(repeat.json['external_alias']==alias)
            self.assertEqual(self.client.post('/api/v1/users/me/onesignal/session',json={'registration_id':registration},headers=self.headers(other)).status_code,403)
            self.assertEqual(self.client.post('/api/v1/users/me/onesignal/devices/'+registration,json={'enabled':True},headers=self.headers(other)).status_code,403)
            self.assertEqual(self.client.post('/api/v1/users/me/onesignal/devices/'+registration,json={'enabled':True},headers=self.headers(owner)).status_code,200)
            with self.app.app_context(),transaction() as c:
                account=one(c,'SELECT encrypted_alias FROM onesignal_push_accounts WHERE user_id=:id',id=owner['id']);self.assertFalse(alias in account['encrypted_alias'])
                dedupe=uuid.uuid4().hex;notify(c,owner['id'],'service.notice','PRIVATE message not for lock screens',dedupe,channels=['push']);nid=scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='push:'+dedupe)
            ProviderFixture.onesignal_mode='unknown';self.drain();self.assertEqual(len(ProviderFixture.onesignal_requests),1)
            with self.app.app_context(),transaction() as c:query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='onesignal_push_queued' AND aggregate_id=:id",id=nid)
            ProviderFixture.onesignal_mode='accepted';self.drain()
            self.assertEqual(len(ProviderFixture.onesignal_records),1);self.assertEqual(len(ProviderFixture.onesignal_requests),2);self.assertEqual(ProviderFixture.onesignal_requests[0],ProviderFixture.onesignal_requests[1]);self.assertEqual(len(ProviderFixture.push_requests),0)
            payload=ProviderFixture.onesignal_requests[0];self.assertTrue(payload['include_aliases']['external_id']==[alias]);self.assertEqual(payload['target_channel'],'push');self.assertNotIn('PRIVATE',json.dumps(payload));self.assertNotIn(owner['id'],json.dumps(payload))
            with self.app.app_context():process(nid)
            self.assertEqual(len(ProviderFixture.onesignal_requests),2)
            with self.app.app_context(),transaction() as c:
                dedupe=uuid.uuid4().hex;notify(c,owner['id'],'service.notice','Opt-out before dispatch',dedupe,channels=['push']);cancelled=scalar(c,'SELECT id FROM notifications WHERE dedupe_key=:key',key='push:'+dedupe)
            self.client.post('/api/v1/users/me/onesignal/devices/'+registration,json={'enabled':False},headers=self.headers(owner));self.drain()
            self.assertEqual(len(ProviderFixture.onesignal_requests),2)
            with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=cancelled),'failed')
        finally:self.app.config.update(previous)

    def test_onesignal_optional_configuration_failure_preserves_account_event(self):
        from app.work import notify
        owner=self.user('homeowner')
        settings={'ONESIGNAL_PUSH_ENABLED':'true','ONESIGNAL_APP_ID':str(uuid.uuid4()),'ONESIGNAL_REST_API_KEY':'qa-push-key','PUSH_ENCRYPTION_KEY':Fernet.generate_key().decode()}
        previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            session=self.client.post('/api/v1/users/me/onesignal/session',json={},headers=self.headers(owner));self.assertEqual(session.status_code,200,session.json)
            self.client.post('/api/v1/users/me/onesignal/devices/'+session.json['registration_id'],json={'enabled':True},headers=self.headers(owner))
            self.app.config['PUSH_ENCRYPTION_KEY']=Fernet.generate_key().decode()
            with self.app.app_context(),transaction() as c:
                dedupe=uuid.uuid4().hex;notify(c,owner['id'],'service.notice','Keep the original account event',dedupe,channels=['push'])
                self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE dedupe_key=:key',key=dedupe),'delivered')
                self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE dedupe_key=:key',key='push:'+dedupe),'failed')
        finally:self.app.config.update(previous)

    def test_automatic_notice_selects_more_than_50_devices_and_rechecks_scope(self):
        ops=self.promote(self.user('homeowner'),'internal_ops');owner=self.user('homeowner');other=self.user('homeowner')
        area=self.client.post('/api/v1/ops/service-areas',json={'name':'QA Estate '+uuid.uuid4().hex,'region':'QA Region '+uuid.uuid4().hex},headers=self.headers(ops));self.assertEqual(area.status_code,201,area.json)
        ids=[]
        for _ in range(55):ids.append(self.provision(owner)['id'])
        outsider=self.provision(other)
        with self.app.app_context(),transaction() as c:query(c,'INSERT INTO device_service_areas(device_id,area_id,assigned_by) SELECT id,:area,:uid FROM unnest(CAST(:ids AS uuid[])) id',ids=ids,area=area.json['id'],uid=ops['id'])
        malformed=self.client.post('/api/v1/communications/previews',json={'title':'Invalid cohort','message':'Reject malformed categories safely.','audience':{'role':[]}},headers=self.headers(ops));self.assertEqual(malformed.status_code,400)
        body={'title':'Automatic estate notice','message':'This notice selects the whole assigned area automatically.','audience':{'area_id':area.json['id'],'role':'homeowner'}}
        p=self.client.post('/api/v1/communications/previews',json=body,headers=self.headers(ops));self.assertEqual(p.status_code,201,p.json);self.assertEqual(p.json['matched_devices'],55);self.assertEqual(p.json['in_app_recipients'],1)
        sent=self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops));self.assertEqual(sent.status_code,201,sent.json);self.assertEqual(sent.json['status'],'audience_queued')
        self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(owner)).json['items'])
        self.drain();self.assertEqual(len(self.client.get('/api/v1/alerts',headers=self.headers(owner)).json['items']),1);self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(other)).json['items'])
        self.assertEqual(self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops)).json['id'],sent.json['id'])
        fresh=self.client.post('/api/v1/communications/previews',json=body,headers=self.headers(ops));self.assertEqual(fresh.status_code,201)
        with self.app.app_context(),transaction() as c:query(c,'DELETE FROM device_service_areas WHERE device_id=:id',id=ids[0])
        changed=self.client.post('/api/v1/communications/send',json={'preview_id':fresh.json['id']},headers=self.headers(ops));self.assertEqual(changed.json['code'],'audience_changed')

    def test_automatic_bill_category_uses_reviewed_responsibility_not_zero_wallet(self):
        ops=self.promote(self.user('homeowner'),'internal_ops');admin=self.promote(self.user('homeowner'),'internal_superadmin');owner=self.user('homeowner');responsible=self.user('tenant');dev=self.provision(owner)
        with self.app.app_context(),transaction() as c:bill=one(c,"INSERT INTO bills(subject_type,subject_id,period_start,period_end,tariff_version,amount_kobo,status) VALUES('device',:device,current_date-30,current_date,:tariff,10000,'overdue') RETURNING id",device=dev['id'],tariff=dev['wallet']['tariff_version'])['id']
        body={'title':'Bill review notice','message':'Please review the issued bill linked to your account.','audience':{'account_state':'overdue_bills'}}
        # Restrict this test to its device through an explicit service area.
        area=self.client.post('/api/v1/ops/service-areas',json={'name':'QA Billing '+uuid.uuid4().hex,'region':'QA'},headers=self.headers(ops)).json['id']
        self.assertEqual(self.client.post('/api/v1/ops/devices/'+dev['id']+'/service-area',json={'area_id':area},headers=self.headers(ops)).status_code,201)
        body['audience']['area_id']=area
        empty=self.client.post('/api/v1/communications/previews',json=body,headers=self.headers(ops));self.assertEqual(empty.json['code'],'audience_empty')
        review={'user_id':responsible['id'],'review_note':'QA supplied bill: reviewed historical account responsibility.'}
        self.assertEqual(self.client.post('/api/v1/ops/bills/'+str(bill)+'/responsibilities',json=review,headers=self.headers(owner)).status_code,403)
        self.assertEqual(self.client.post('/api/v1/ops/bills/'+str(bill)+'/responsibilities',json=review,headers=self.headers(admin)).status_code,201)
        p=self.client.post('/api/v1/communications/previews',json=body,headers=self.headers(ops));self.assertEqual(p.status_code,201,p.json);self.assertEqual(p.json['in_app_recipients'],1)
        sent=self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops));self.assertEqual(sent.status_code,201,sent.json)
        # The bill is paid before fanout; stale debt notices must not be delivered.
        with self.app.app_context(),transaction() as c:query(c,"UPDATE bills SET status='paid' WHERE id=:id",id=bill)
        self.drain();self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(responsible)).json['items']);self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(owner)).json['items'])
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM service_notice_recipient_work WHERE dispatch_id=:id',id=sent.json['id']),'skipped')

    def test_automatic_501_recipient_fanout_is_bounded_durable_and_duplicate_safe(self):
        from app.notice_fanout import process
        ops=self.promote(self.user('homeowner'),'internal_ops');area=self.client.post('/api/v1/ops/service-areas',json={'name':'QA scale '+uuid.uuid4().hex,'region':'QA Scale'},headers=self.headers(ops)).json['id']
        # Scale-only graph fixture; these are not claimed as verified real signups.
        users=[str(uuid.uuid4()) for _ in range(501)]
        with self.app.app_context(),transaction() as c:
            query(c,'INSERT INTO auth.users(id) SELECT id FROM unnest(CAST(:ids AS uuid[])) id',ids=users)
            query(c,"INSERT INTO profiles(id,email,full_name,role,onboarding_completed_at) SELECT id,'qa-scale-'||id::text||'@example.test','Bulk QA graph fixture','homeowner',now() FROM unnest(CAST(:ids AS uuid[])) id",ids=users)
            query(c,"INSERT INTO devices(profile,owner_id) SELECT 'pole_device',id FROM unnest(CAST(:ids AS uuid[])) id",ids=users)
            query(c,'INSERT INTO device_service_areas(device_id,area_id,assigned_by) SELECT id,:area,:uid FROM devices WHERE owner_id=ANY(CAST(:ids AS uuid[]))',ids=users,area=area,uid=ops['id'])
        p=self.client.post('/api/v1/communications/previews',json={'title':'QA bulk service update','message':'This is an isolated scale fixture for durable audience fanout.','audience':{'area_id':area}},headers=self.headers(ops));self.assertEqual(p.status_code,201,p.json);self.assertEqual(p.json['in_app_recipients'],501)
        sent=self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops));self.assertEqual(sent.status_code,201,sent.json)
        with self.app.app_context(),transaction() as c:
            jobs=rows(c,"SELECT payload FROM outbox WHERE aggregate_id=:id AND event_type='service_notice_fanout'",id=sent.json['id']);self.assertEqual(len(jobs),6);self.assertTrue(all(len(j['payload']['recipient_ids'])<=100 for j in jobs))
        self.drain()
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,"SELECT count(*) FROM service_notice_recipient_work WHERE dispatch_id=:id AND status='committed'",id=sent.json['id']),501)
        with self.app.app_context():process(jobs[0]['payload'])
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE dedupe_key LIKE :prefix",prefix='notice:'+sent.json['id']+':%'),501)

    def test_real_auth_rejects_wrong_password_and_persists_restart(self):
        u=self.user();bad=self.client.post('/api/v1/auth/login',json={'phone':u['phone'],'password':'wrong-password'});self.assertEqual(bad.status_code,401)
        other=create_app(self.settings);r=other.test_client().post('/api/v1/auth/login',json={'phone':u['phone'],'password':u['password']});self.assertEqual(r.status_code,200,r.json);self.assertEqual(r.json['user_id'],u['id']);other.db_engine.dispose()
    def test_explicit_consent_and_email_password_identity(self):
        from app.live_auth import legal_versions
        from app.providers import auth_request
        with self.app.app_context():
            versions=legal_versions();enabled=(auth_request('settings').get('external') or {}).get('email')
        if not enabled:self.skipTest('Requires the isolated email-enabled GoTrue QA stack')
        body={'email':'qa-'+uuid.uuid4().hex+'@example.test','password':'QA-email-password-42','role':'homeowner','full_name':'Email QA account',**versions}
        self.assertEqual(self.client.post('/api/v1/auth/signup',json=body).json['code'],'consent_required')
        self.assertEqual(self.client.post('/api/v1/auth/signup',json=body|{'accepted_terms':True,'terms_version':'outdated'}).status_code,400)
        created=self.client.post('/api/v1/auth/signup',json=body|{'accepted_terms':True});self.assertEqual(created.status_code,200,created.json)
        self.assertFalse(created.json['onboarding_required'])
        login=self.client.post('/api/v1/auth/login',json={'email':body['email'].upper(),'password':body['password']});self.assertEqual(login.status_code,200,login.json)
        u={'id':created.json['user_id'],'token':login.json['access_token']}
        profile=self.client.get('/api/v1/users/me/context',headers=self.headers(u));self.assertEqual(profile.status_code,200);self.assertIsNone(profile.json['authorized_context']['phone']);self.assertEqual(profile.json['authorized_context']['email'],body['email'])
        self.assertEqual(self.client.post('/api/v1/payments/checkout',json={},headers=self.headers(u)).json['code'],'phone_verification_required')
        self.assertEqual(self.client.post('/api/v1/auth/step-up/challenges',json={},headers=self.headers(u)).json['code'],'phone_verification_required')
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT count(*) FROM account_consents WHERE user_id=:id',id=u['id']),1)
    def test_verified_external_identity_requires_profile_consent_and_cannot_choose_staff(self):
        from app.providers import auth_request
        from app.live_auth import legal_versions
        with self.app.app_context():
            if not (auth_request('settings').get('external') or {}).get('email'):self.skipTest('Requires email-enabled QA GoTrue')
            result=auth_request('signup','POST',{'email':'external-'+uuid.uuid4().hex+'@example.test','password':'QA-external-password-42'})
            versions=legal_versions()
        u={'id':result['user']['id'],'token':result['access_token']};h=self.headers(u)
        self.assertEqual(self.client.get('/api/v1/users/me/context',headers=h).json['code'],'profile_required')
        refresh=self.client.post('/api/v1/auth/refresh',json={'refresh_token':result['refresh_token']});self.assertEqual(refresh.status_code,200);self.assertTrue(refresh.json['onboarding_required'])
        self.assertEqual(self.client.get('/api/v1/auth/onboarding',headers=h).status_code,200)
        body={'full_name':'External identity QA','role':'internal_superadmin','accepted_terms':True,**versions}
        self.assertEqual(self.client.post('/api/v1/auth/onboarding',json=body,headers=h).status_code,403)
        body['role']='tenant';body['accepted_terms']=False
        self.assertEqual(self.client.post('/api/v1/auth/onboarding',json=body,headers=h).json['code'],'consent_required')
        body['accepted_terms']=True
        self.assertEqual(self.client.post('/api/v1/auth/onboarding',json=body,headers=h).status_code,200)
        body['role']='internal_superadmin'
        self.assertEqual(self.client.post('/api/v1/auth/onboarding',json=body,headers=h).json['role'],'tenant')
        self.assertEqual(self.client.get('/api/v1/users/me/context',headers=h).status_code,200)
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT count(*) FROM account_consents WHERE user_id=:id',id=u['id']),1)
    def test_google_start_is_pkce_bound_to_fixed_origin_and_configuration(self):
        from unittest.mock import patch
        from urllib.parse import urlparse,parse_qs
        body={'code_challenge':'a'*43,'flow_id':'b'*64,'redirect_to':'https://untrusted.example/steal'}
        self.assertEqual(self.client.post('/api/v1/auth/oauth/start',json=body).status_code,503)
        with patch('app.live_auth.auth_request',return_value={'external':{'google':True}}):
            response=self.client.post('/api/v1/auth/oauth/start',json=body)
            self.assertEqual(response.status_code,200,response.json);params=parse_qs(urlparse(response.json['url']).query)
            self.assertEqual(params['redirect_to'],['http://localhost:3000/auth/callback?flow_id='+'b'*64]);self.assertEqual(params['code_challenge_method'],['s256'])
            self.assertEqual(self.client.post('/api/v1/auth/oauth/start',json=body|{'flow_id':'bad'}).status_code,400)
        self.assertEqual(self.client.post('/api/v1/auth/oauth/exchange',json={'code':'x','code_verifier':'bad'}).status_code,400)
    def test_web_push_encrypts_private_payload_and_handles_unknown_expiry_and_optout(self):
        import tempfile,base64,http_ece,jwt
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        from app.work import notify
        from app.web_push import process_push
        user=self.user('homeowner');other=self.user('homeowner')
        vapid=ec.generate_private_key(ec.SECP256R1());receiver=ec.generate_private_key(ec.SECP256R1());auth=secrets.token_bytes(16)
        encode=lambda raw:base64.urlsafe_b64encode(raw).decode().rstrip('=')
        origin='http://127.0.0.1:'+str(self.http.server_port)
        sub={'endpoint':origin+'/push/'+uuid.uuid4().hex,'keys':{'p256dh':encode(receiver.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)),'auth':encode(auth)}}
        with tempfile.NamedTemporaryFile(suffix='.pem') as file:
            file.write(vapid.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));file.flush()
            settings={'WEB_PUSH_ENABLED':'true','VAPID_PRIVATE_KEY_FILE':file.name,'VAPID_SUBJECT':'mailto:qa@example.test','PUSH_ENCRYPTION_KEY':Fernet.generate_key().decode()}
            previous={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
            try:
                endpoint='/api/v1/users/me/push-subscriptions'
                bad=sub|{'endpoint':'https://127.0.0.1/private'};self.assertEqual(self.client.post(endpoint,json=bad,headers=self.headers(user)).status_code,400)
                bad=sub|{'endpoint':'https://fcm.googleapis.com:bad/push'};self.assertEqual(self.client.post(endpoint,json=bad,headers=self.headers(user)).status_code,400)
                self.assertEqual(self.client.post(endpoint,json=sub,headers=self.headers(user)).status_code,201)
                self.assertEqual(self.client.post(endpoint,json=sub,headers=self.headers(other)).status_code,409)
                with self.app.app_context(),transaction() as c:
                    stored=one(c,'SELECT * FROM push_subscriptions WHERE user_id=:id',id=user['id']);self.assertNotIn(sub['endpoint'],stored['encrypted_subscription'])
                ops=self.promote(self.user('homeowner'),'internal_ops');device=self.provision(user)
                preview=self.client.post('/api/v1/communications/previews',json={'title':'Private service update','message':'Private test message must not enter the push payload.','device_ids':[device['id']],'channels':['in_app','push']},headers=self.headers(ops));self.assertEqual(preview.status_code,201,preview.json);self.assertEqual(preview.json['push_subscriptions'],1)
                self.assertEqual(self.client.post('/api/v1/communications/send',json={'preview_id':preview.json['id']},headers=self.headers(ops)).status_code,201)
                self.drain();self.assertEqual(len(ProviderFixture.push_requests),1)
                sent=ProviderFixture.push_requests[-1];plain=json.loads(http_ece.decrypt(sent['raw'],private_key=receiver,auth_secret=auth,version='aes128gcm'));self.assertEqual(set(plain),{'id'})
                token=sent['authorization'].split('t=')[1].split(',')[0]
                claims=jwt.decode(token,vapid.public_key(),algorithms=['ES256'],audience=origin);self.assertEqual(claims['sub'],'mailto:qa@example.test')
                with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=plain['id']),'provider_accepted')
                for mode in ('unknown','expired','optout'):
                    self.assertEqual(self.client.post(endpoint,json=sub,headers=self.headers(user)).status_code,201)
                    ProviderFixture.push_mode=mode
                    with self.app.app_context(),transaction() as c:
                        notify(c,user['id'],'supply.restored','Private update',uuid.uuid4().hex)
                        delivery=one(c,"SELECT d.id FROM push_deliveries d JOIN push_subscriptions s ON s.id=d.subscription_id WHERE s.user_id=:id AND d.status='queued'",id=user['id'])
                    if mode=='optout':self.assertEqual(self.client.delete(endpoint,json={'endpoint':sub['endpoint']},headers=self.headers(user)).status_code,200)
                    before=len(ProviderFixture.push_requests);self.drain()
                    with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM push_deliveries WHERE id=:id',id=delivery['id']),{'unknown':'unknown','expired':'expired','optout':'opted_out'}[mode])
                    with self.app.app_context():process_push(delivery['id'])
                    self.assertEqual(len(ProviderFixture.push_requests),before+(0 if mode=='optout' else 1))
            finally:self.app.config.update(previous)
    def test_staff_notice_preview_delivery_and_duplicate_send_are_scoped(self):
        user=self.user('homeowner');stranger=self.user('homeowner');ops=self.promote(self.user('homeowner'),'internal_ops');dev=self.provision(user);second=self.provision(user)
        path='/api/v1/communications';body={'title':'Connection review','message':'We are reviewing your recorded connection interruption.','device_ids':[dev['id'],second['id']],'channels':['in_app']}
        self.assertEqual(self.client.post(path+'/previews',json=body,headers=self.headers(user)).status_code,403)
        preview=self.client.post(path+'/previews',json=body,headers=self.headers(ops));self.assertEqual(preview.status_code,201,preview.json);self.assertEqual(preview.json['in_app_recipients'],1)
        self.assertNotIn('recipient_ids',preview.json)
        self.assertEqual(self.client.post(path+'/send',json={'preview_id':preview.json['id']},headers=self.headers(stranger)).status_code,403)
        sent=self.client.post(path+'/send',json={'preview_id':preview.json['id']},headers=self.headers(ops));self.assertEqual(sent.status_code,201,sent.json)
        again=self.client.post(path+'/send',json={'preview_id':preview.json['id']},headers=self.headers(ops));self.assertEqual(again.json['id'],sent.json['id'])
        notices=self.client.get('/api/v1/alerts',headers=self.headers(user)).json['items'];self.assertEqual(len([n for n in notices if n['template_key']=='service.notice']),1)
        self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(stranger)).json['items'])
        fresh=self.client.post(path+'/previews',json=body,headers=self.headers(ops));self.assertEqual(fresh.status_code,201)
        self.assertEqual(self.client.post(path+'/send',json={'preview_id':fresh.json['id']},headers=self.headers(ops)).status_code,429)
    def test_notice_send_rechecks_changed_device_ownership(self):
        a=self.user('homeowner');b=self.user('homeowner');ops=self.promote(self.user('homeowner'),'internal_ops');dev=self.provision(a)
        p=self.client.post('/api/v1/communications/previews',json={'title':'Review','message':'Please review the latest account service update.','device_ids':[dev['id']]},headers=self.headers(ops));self.assertEqual(p.status_code,201,p.json)
        # Isolated authority-change fixture, not a production ownership-transfer API.
        with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET owner_id=:owner WHERE id=:id',owner=b['id'],id=dev['id'])
        r=self.client.post('/api/v1/communications/send',json={'preview_id':p.json['id']},headers=self.headers(ops));self.assertEqual(r.status_code,409,r.json);self.assertEqual(r.json['code'],'audience_changed')
    def test_utility_notices_require_reviewed_grant_device_scope_and_current_optin(self):
        owner=self.user('homeowner');other=self.user('homeowner');dev=self.provision(owner);out_of_scope=self.provision(other);utility=self.promote(self.user('homeowner'),'nepa_staff');admin=self.promote(self.user('homeowner'),'internal_superadmin')
        with self.app.app_context(),transaction() as c:
            org=one(c,'INSERT INTO organizations(name,subdomain) VALUES(:name,:sub) RETURNING id',name='QA notice utility',sub='qa-notice-'+uuid.uuid4().hex[:10])['id']
            query(c,"INSERT INTO memberships(user_id,role,organization_id) VALUES(:uid,'nepa_staff',:org)",uid=utility['id'],org=org)
            query(c,'INSERT INTO utility_device_scopes(organization_id,device_id,granted_by) VALUES(:org,:did,:uid)',org=org,did=dev['id'],uid=admin['id'])
        path='/api/v1/communications';body={'organization_id':str(org),'title':'Service notice','message':'Scheduled service review for your assigned connection.','device_ids':[dev['id']]}
        self.assertEqual(self.client.post(path+'/previews',json=body,headers=self.headers(utility)).status_code,403)
        grant='/api/v1/ops/organizations/'+str(org)+'/notice-grant';review={'enabled':True,'valid_days':30,'review_note':'Isolated QA authority review; no real utility agreement.'}
        self.assertEqual(self.client.post(grant,json=review,headers=self.headers(utility)).status_code,403)
        self.assertEqual(self.client.post(grant,json=review,headers=self.headers(admin)).status_code,201)
        denied=self.client.post(path+'/previews',json={'organization_id':str(org),'title':'Private bill cohort','message':'A utility account must not select customer financial categories.','audience':{'account_state':'overdue_bills'}},headers=self.headers(utility));self.assertEqual(denied.status_code,403);self.assertEqual(denied.json['code'],'scope_denied')
        empty=self.client.post(path+'/previews',json=body,headers=self.headers(utility));self.assertEqual(empty.json['code'],'audience_empty')
        self.assertEqual(self.client.patch('/api/v1/users/me/preferences',json={'utility_notices_enabled':True},headers=self.headers(owner)).status_code,200)
        self.assertEqual(self.client.post(path+'/previews',json=body|{'device_ids':[out_of_scope['id']]},headers=self.headers(utility)).status_code,403)
        p=self.client.post(path+'/previews',json=body,headers=self.headers(utility));self.assertEqual(p.status_code,201,p.json)
        self.client.patch('/api/v1/users/me/preferences',json={'utility_notices_enabled':False},headers=self.headers(owner))
        self.assertEqual(self.client.post(path+'/send',json={'preview_id':p.json['id']},headers=self.headers(utility)).json['code'],'audience_changed')
        self.client.patch('/api/v1/users/me/preferences',json={'utility_notices_enabled':True},headers=self.headers(owner))
        p=self.client.post(path+'/previews',json=body,headers=self.headers(utility))
        self.assertEqual(self.client.post(grant,json=review|{'enabled':False,'expected_version':1},headers=self.headers(admin)).status_code,201)
        self.assertEqual(self.client.post(path+'/send',json={'preview_id':p.json['id']},headers=self.headers(utility)).status_code,403)
        self.assertEqual(self.client.post(grant,json=review|{'expected_version':2},headers=self.headers(admin)).status_code,201)
        sent=self.client.post(path+'/send',json={'preview_id':p.json['id']},headers=self.headers(utility));self.assertEqual(sent.status_code,201,sent.json)
        self.assertEqual(self.client.get('/api/v1/alerts',headers=self.headers(owner)).json['items'][0]['template_key'],'utility.notice')
        self.assertFalse(self.client.get('/api/v1/alerts',headers=self.headers(other)).json['items'])
    def test_privileged_role_cannot_self_register(self):
        for role in('internal_superadmin','nepa_staff','installer','agent','referrer'):
            r=self.client.post('/api/v1/auth/signup',json={'phone':'+15550001001','password':'valid-password-123','full_name':'No privileges','role':role});self.assertEqual(r.status_code,403)
    def test_administrator_handoffs_and_staff_release_preserve_scope(self):
        owner=self.user('homeowner');admin=self.promote(self.user(),'internal_superadmin');outsider=self.user();dev=self.provision(owner)
        with self.app.app_context(),transaction() as c:
            bill=one(c,"INSERT INTO bills(subject_type,subject_id,period_start,period_end,tariff_version,amount_kobo) VALUES('device',:device,current_date-30,current_date,:tariff,10000) RETURNING id",device=dev['id'],tariff=dev['wallet']['tariff_version'])['id']
        for kind,role in (('support','internal_support'),('dispute','internal_finance')):
            first=self.promote(self.user(),role);second=self.promote(self.user(),role)
            created=self.client.post('/api/v1/support/tickets' if kind=='support' else '/api/v1/disputes',json={'category':'device','subject':'Handoff scope','message':'Review handoff'} if kind=='support' else {'bill_id':str(bill),'note':'Review handoff'},headers=self.headers(owner))
            self.assertEqual(created.status_code,201,created.json);cid=created.json['id'];base='/api/v1/support/tickets/'+cid if kind=='support' else '/api/v1/disputes/'+cid
            detail=base if kind=='support' else base+'/meeting-view'
            def act(user,action,version,target=None,key=None):return self.client.post(base+'/workflow',json={'action':action,'version':version,'assignee_id':target,'note':'Reviewed staff handoff.'},headers=self.headers(user,key))
            self.assertEqual(act(owner,'assign',1,first['id']).status_code,403)
            self.assertEqual(act(second,'assign',1,first['id']).status_code,403)
            self.assertEqual(act(admin,'assign',1,outsider['id']).status_code,400)
            key=str(uuid.uuid4());assigned=act(admin,'assign',1,first['id'],key);self.assertEqual(assigned.status_code,200,assigned.json);self.assertEqual(act(admin,'assign',1,first['id'],key).json,assigned.json)
            self.assertEqual(act(admin,'assign',1,second['id']).status_code,409)
            self.assertEqual(act(second,'release',2).status_code,403)
            self.assertEqual(act(first,'release',2).status_code,200)
            self.assertEqual(act(admin,'assign',3,first['id']).status_code,200)
            with self.app.app_context(),transaction() as c:
                query(c,"UPDATE profiles SET role='tenant' WHERE id=:id",id=first['id'])
                count=scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:id AND template_key=:template",id=first['id'],template=kind+'.assigned')
            self.assertEqual(self.client.get(detail,headers=self.headers(first)).status_code,404)
            self.assertEqual(act(admin,'assign',4,first['id']).status_code,400)
            self.assertEqual(act(admin,'assign',4,second['id']).status_code,200)
            view=self.client.get(detail,headers=self.headers(admin));self.assertNotIn(first['id'],[u['id'] for u in view.json['responders']]);self.assertEqual(view.json['assigned_to'],second['id'])
            self.assertEqual(self.client.get(detail,headers=self.headers(second)).json['responders'],[])
            with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:id AND template_key=:template",id=first['id'],template=kind+'.assigned'),count)
            self.assertEqual(act(second,'release',5).status_code,200)
            self.assertIsNone(self.client.get(detail,headers=self.headers(admin)).json['assigned_to'])

    def test_tenant_bills_and_disputes_exclude_previous_occupancy(self):
        landlord=self.user('landlord');tenant=self.user();dev=self.provision(landlord)
        bid=self.client.post('/api/v1/buildings',json={'name':'Period privacy','address':'QA only','meter_type':'with_meter'},headers=self.headers(landlord)).json['building_id']
        rid=self.client.post('/api/v1/buildings/'+bid+'/rooms',json={'label':'Period room'},headers=self.headers(landlord)).json['room_id']
        with self.app.app_context(),transaction() as c:
            query(c,'UPDATE devices SET room_id=:room,building_id=:building WHERE id=:id',room=rid,building=bid,id=dev['id'])
            query(c,"INSERT INTO occupancies(room_id,tenant_id,start_at) VALUES(:room,:uid,now()-interval '45 days')",room=rid,uid=tenant['id'])
            old=one(c,"INSERT INTO bills(subject_type,subject_id,period_start,period_end,tariff_version,amount_kobo) VALUES('device',:device,current_date-90,current_date-60,:tariff,9000) RETURNING id",device=dev['id'],tariff=dev['wallet']['tariff_version'])['id']
            current=one(c,"INSERT INTO bills(subject_type,subject_id,period_start,period_end,tariff_version,amount_kobo) VALUES('device',:device,current_date-30,current_date,:tariff,10000) RETURNING id",device=dev['id'],tariff=dev['wallet']['tariff_version'])['id']
        listed=self.client.get('/api/v1/bills',headers=self.headers(tenant));self.assertEqual(listed.status_code,200,listed.json);self.assertEqual([b['id'] for b in listed.json['items']],[str(current)])
        self.assertEqual(self.client.post('/api/v1/disputes',json={'bill_id':str(old),'note':'Old bill concern'},headers=self.headers(tenant)).status_code,404)
        self.assertEqual(self.client.post('/api/v1/disputes',json={'bill_id':str(current),'note':'Current bill concern'},headers=self.headers(tenant)).status_code,201)

    def test_dispute_review_freezes_evidence_and_never_adjusts_money(self):
        owner=self.user('homeowner');stranger=self.user();reviewer=self.user();other=self.user();dev=self.provision(owner)
        with self.app.app_context(),transaction() as c:
            for u in (reviewer,other):query(c,"UPDATE profiles SET role='internal_finance' WHERE id=:id",id=u['id'])
            bill=one(c,"INSERT INTO bills(subject_type,subject_id,period_start,period_end,tariff_version,amount_kobo,status) VALUES('device',:device,current_date-30,current_date,:tariff,10000,'unpaid') RETURNING id",device=dev['id'],tariff=dev['wallet']['tariff_version'])['id']
        payload={'bill_id':str(bill),'note':'Please review this bill calculation.'}
        created=self.client.post('/api/v1/disputes',json=payload,headers=self.headers(owner));self.assertEqual(created.status_code,201,created.json);did=created.json['id'];url='/api/v1/disputes/'+did
        self.assertEqual(self.client.post('/api/v1/disputes',json=payload,headers=self.headers(owner)).status_code,409)
        self.assertEqual(self.client.get(url+'/meeting-view',headers=self.headers(stranger)).status_code,404)
        queue=self.client.get('/api/v1/disputes',headers=self.headers(reviewer));self.assertIn(did,[d['id'] for d in queue.json['items']])
        def act(user,action,version,key=None):return self.client.post(url+'/workflow',json={'action':action,'version':version,'note':'Reviewed calculation and evidence.'},headers=self.headers(user,key))
        self.assertEqual(act(owner,'claim',1).status_code,403)
        key=str(uuid.uuid4());claim=act(reviewer,'claim',1,key);self.assertEqual(claim.status_code,200,claim.json);self.assertEqual(act(reviewer,'claim',1,key).json,claim.json)
        self.assertEqual(act(other,'claim',2).status_code,409)
        self.assertEqual(act(reviewer,'respond',1).status_code,409)
        self.assertEqual(act(reviewer,'respond',2).json['status'],'responded')
        self.assertEqual(act(owner,'escalate',3).json['status'],'escalated')
        closed=act(reviewer,'close_no_adjustment',4);self.assertEqual(closed.json['status'],'closed_no_adjustment')
        self.assertEqual(self.client.post(url+'/messages',json={'message':'Additional detail'},headers=self.headers(owner)).status_code,409)
        self.assertEqual(act(owner,'reopen',5).json['status'],'open')
        self.assertEqual(self.client.post(url+'/messages',json={'message':'Additional detail'},headers=self.headers(owner)).status_code,201)
        view=self.client.get(url+'/meeting-view',headers=self.headers(owner));self.assertEqual(view.json['evidence_snapshot']['amount_kobo'],10000);self.assertEqual(len(view.json['decisions']),2);self.assertEqual(len(view.json['messages']),6)
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT amount_kobo FROM bills WHERE id=:id',id=bill),10000)
            self.assertEqual(scalar(c,'SELECT available_kobo FROM wallets WHERE device_id=:id',id=dev['id']),0)
            query(c,"UPDATE profiles SET role='tenant' WHERE id=:id",id=reviewer['id'])
        self.assertEqual(self.client.get(url+'/meeting-view',headers=self.headers(reviewer)).status_code,404)
        from sqlalchemy.exc import DBAPIError
        with self.assertRaises(DBAPIError) as rejected:
            with self.app.app_context(),transaction() as c:query(c,"UPDATE disputes SET evidence_snapshot='{}'::jsonb WHERE id=:id",id=did)
        self.assertEqual(rejected.exception.orig.sqlstate,'P0001')

    def test_support_claim_resolution_reopen_and_scope(self):
        owner=self.user('homeowner');stranger=self.user();support=self.user();colleague=self.user()
        with self.app.app_context(),transaction() as c:
            for user in (support,colleague):query(c,"UPDATE profiles SET role='internal_support' WHERE id=:id",id=user['id'])
        created=self.client.post('/api/v1/support/tickets',json={'category':'device','subject':'Intermittent reading','message':'Please investigate'},headers=self.headers(owner))
        self.assertEqual(created.status_code,201);tid=created.json['id'];url='/api/v1/support/tickets/'+tid
        self.assertEqual(self.client.get(url,headers=self.headers(stranger)).status_code,404)
        queue=self.client.get('/api/v1/support/tickets',headers=self.headers(support));self.assertIn(tid,[t['id'] for t in queue.json['items']])
        def change(user,action,version,key=None):return self.client.post(url+'/workflow',json={'action':action,'version':version,'note':'Reviewed request update'},headers=self.headers(user,key))
        self.assertEqual(change(owner,'claim',1).status_code,403)
        self.assertEqual(change(support,'resolve',1).status_code,409)
        key=str(uuid.uuid4());claimed=change(support,'claim',1,key);self.assertEqual(claimed.status_code,200,claimed.json)
        self.assertEqual(change(support,'claim',1,key).json,claimed.json)
        self.assertEqual(change(colleague,'claim',2).status_code,409)
        self.assertEqual(change(support,'resolve',1).status_code,409)
        waiting=change(support,'waiting_provider',2);self.assertEqual(waiting.status_code,200,waiting.json)
        resolved=change(support,'resolve',3);self.assertEqual(resolved.json['status'],'resolved')
        self.assertEqual(self.client.post(url+'/messages',json={'message':'Extra detail'},headers=self.headers(owner)).status_code,409)
        reopened=change(owner,'reopen',4);self.assertEqual(reopened.json['status'],'reopened')
        self.assertEqual(self.client.post(url+'/messages',json={'message':'Extra detail'},headers=self.headers(owner)).status_code,201)
        detail=self.client.get(url,headers=self.headers(owner));self.assertEqual(detail.json['version'],5);self.assertFalse(detail.json['can_manage']);self.assertEqual(len(detail.json['messages']),5)
        self.assertEqual(self.client.get('/api/v1/support/tickets?offset=invalid',headers=self.headers(owner)).status_code,400)
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:id AND template_key='support.updated' AND channel='in_app'",id=owner['id']),3)
            self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:id AND template_key='support.updated' AND channel='in_app'",id=support['id']),2)
            query(c,"UPDATE profiles SET role='tenant' WHERE id=:id",id=support['id'])
        self.assertEqual(self.client.get(url,headers=self.headers(support)).status_code,404)

    def test_building_scope_idempotency_and_durable_support(self):
        owner=self.user('landlord');stranger=self.user('landlord');headers=self.headers(owner);body={'name':'Real persistent building','address':'QA fixture address','meter_type':'with_meter'}
        first=self.client.post('/api/v1/buildings',json=body,headers=headers);self.assertEqual(first.status_code,201,first.json)
        again=self.client.post('/api/v1/buildings',json=body,headers=headers);self.assertEqual(first.json,again.json)
        conflict=self.client.post('/api/v1/buildings',json=body|{'name':'Different'},headers=headers);self.assertEqual(conflict.status_code,409)
        bid=first.json['building_id'];deny=self.client.get(f'/api/v1/buildings/{bid}/rooms',headers=self.headers(stranger));self.assertEqual(deny.status_code,404)
        ticket=self.client.post('/api/v1/support/tickets',json={'category':'device','subject':'Saved support request','message':'Persistence test'},headers=self.headers(owner));self.assertEqual(ticket.status_code,201,ticket.json)
        restarted=create_app(self.settings);result=restarted.test_client().get('/api/v1/support/tickets/'+ticket.json['id'],headers=self.headers(owner));self.assertEqual(result.status_code,200);self.assertEqual(result.json['subject'],'Saved support request');restarted.db_engine.dispose()
        self.assertEqual(self.client.get('/api/v1/support/tickets/'+ticket.json['id'],headers=self.headers(stranger)).status_code,404)
    def test_new_account_has_no_invented_readings_or_balances(self):
        u=self.user();r=self.client.get('/api/v1/dashboard/tenant',headers=self.headers(u));self.assertEqual(r.status_code,200);self.assertEqual(r.json['devices'],[])
        self.assertEqual(self.client.get('/api/v1/alerts',headers=self.headers(u)).json['items'],[])
    def test_unconfigured_provider_never_fabricates_meter(self):
        settings=self.settings|{'VTPASS_API_KEY':''};app=create_app(settings);r=app.test_client().post('/api/v1/meters/validate',json={'meter_number':'04217839011'});self.assertEqual(r.status_code,503);self.assertNotIn('valid',r.json);app.db_engine.dispose()
    def test_signed_telemetry_durable_ack_conflict_and_worker_dedup(self):
        u=self.user();d=self.provision(u);env=self.envelope(d)
        first=self.client.post('/api/v1/device/events',json=env);self.assertEqual(first.status_code,200,first.json)
        self.assertEqual(self.client.post('/api/v1/device/events',json=env).json,first.json)
        altered=json.loads(__import__('base64').urlsafe_b64decode(env['payload_b64']+'='*((-len(env['payload_b64']))%4)));altered['metrics']['current_ma']=5
        self.assertEqual(self.client.post('/api/v1/device/events',json=sign(altered,d['key'])).status_code,409)
        tampered=env|{'signature':'0'*64};self.assertEqual(self.client.post('/api/v1/device/events',json=tampered).status_code,401)
        self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT count(*) FROM readings WHERE device_id=:id',id=d['id']),1);self.assertEqual(scalar(c,'SELECT count(*) FROM usage_postings u JOIN readings r ON u.reading_id=r.id WHERE r.device_id=:id',id=d['id']),1)
    def test_forged_webhook_cannot_credit_and_real_signature_credits_once(self):
        u=self.user();d=self.provision(u);p=self.payment(u,d);before=ProviderFixture.vends
        bad=self.client.post('/api/v1/webhooks/payment',json={'event':'charge.success','data':{'reference':p['provider_reference']}});self.assertEqual(bad.status_code,401)
        self.assertEqual(self.signed_webhook(p).status_code,200);self.assertEqual(self.signed_webhook(p).json['status'],'already_processed');self.drain();self.attest(u,p)
        with self.app.app_context(),transaction() as c:
            wallet=one(c,'SELECT * FROM wallets WHERE id=:id',id=d['wallet']['id']);self.assertEqual(wallet['available_mwh'],5000000);self.assertEqual(wallet['reserved_mwh'],0)
            self.assertEqual(scalar(c,'SELECT count(*) FROM ledger_transactions WHERE provider_reference=:ref',ref='credit:'+str(p['id'])),1)
        self.assertEqual(ProviderFixture.vends-before,1)
    def test_wrong_verified_amount_rejected(self):
        u=self.user();d=self.provision(u);p=self.payment(u,d);ProviderFixture.records[p['provider_reference']]['amount']=1
        self.assertEqual(self.signed_webhook(p).status_code,409)
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
    def test_receipts_are_owned_by_payer(self):
        a=self.user();b=self.user();d=self.provision(a);p=self.payment(a,d)
        self.assertEqual(self.client.get('/api/v1/payments/'+str(p['id']),headers=self.headers(b)).status_code,404)
    def test_sts_token_requires_separate_entry_attestation(self):
        u=self.user();d=self.provision(u);ProviderFixture.token='00000000000000000001';ProviderFixture.key_changes={'kct1':'00000000000000000002','kct2':'00000000000000000003'};p=self.payment(u,d);self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
        receipt=self.client.get('/api/v1/public/payments/'+p['status_token']).json;self.assertEqual(receipt['meter_token'],'00000000000000000001');self.assertEqual([t['token'] for t in receipt['key_change_tokens']],['00000000000000000002','00000000000000000003'])
        r=self.client.post('/api/v1/payments/'+str(p['id'])+'/confirm-meter-entry',json={'confirmed':True},headers=self.headers(u));self.assertEqual(r.status_code,200,r.json)
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),5000000)
        recovered=self.client.get('/api/v1/payments/'+str(p['id']),headers=self.headers(u));self.assertEqual(recovered.json['meter_token'],'00000000000000000001');self.assertEqual(len(recovered.json['key_change_tokens']),2)
    def test_command_requires_step_up_and_signed_physical_receipt(self):
        u=self.user();d=self.provision(u);target={'device_id':d['id'],'state':'off'}
        with self.app.app_context(),transaction() as c:query(c,"UPDATE feature_flags SET enabled_globally=true WHERE key='pro_relay_control'")
        with self.app.app_context(),transaction() as c:
            ch=one(c,'INSERT INTO step_up_challenges(user_id,operation_hash,scope_ids,verified_at) VALUES(:uid,:hash,CAST(:ids AS uuid[]),now()) RETURNING id',uid=u['id'],hash=hashlib.sha256(canonical(target)).hexdigest(),ids=[d['id']])
        r=self.client.post('/api/v1/devices/'+d['id']+'/relay',json={'state':'off','authorization_ref':str(ch['id'])},headers=self.headers(u));self.assertEqual(r.status_code,202,r.json)
        poll=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));self.assertEqual(poll.status_code,200,poll.json);self.assertEqual(len(poll.json['commands']),1)
        from app.protocol import verify
        cmd=verify(poll.json['commands'][0],d['command_key']);self.assertFalse(cmd['on'])
        receipt=self.envelope(d,'command_receipt',command_id=cmd['command_id'],command_seq=cmd['seq'],result='applied',observed_on=False,observed_at_ms=int(datetime.now(timezone.utc).timestamp()*1000))
        result=self.client.post('/api/v1/device/receipts',json=receipt);self.assertEqual(result.status_code,200,result.json)
        activity=self.client.get('/api/v1/devices/'+d['id']+'/commands',headers=self.headers(u));self.assertEqual(activity.json['items'][0]['status'],'applied')
        replay=self.client.post('/api/v1/devices/'+d['id']+'/relay',json={'state':'off','authorization_ref':str(ch['id'])},headers=self.headers(u));self.assertEqual(replay.status_code,403)

    def promote(self,u,role):
        with self.app.app_context(),transaction() as c:query(c,'UPDATE profiles SET role=:role WHERE id=:id',role=role,id=u['id'])
        u['role']=role;return u
    def test_landlord_room_invitation_claim_and_tenant_measurement_journey(self):
        landlord=self.user('landlord');tenant=self.user();outsider=self.user();ops=self.promote(self.user('homeowner'),'internal_ops')
        bid=self.client.post('/api/v1/buildings',json={'name':'Journey house','address':'QA only','meter_type':'with_meter'},headers=self.headers(landlord)).json['building_id']
        rr=self.client.post(f'/api/v1/buildings/{bid}/rooms',json={'label':'Room A'},headers=self.headers(landlord));self.assertEqual(rr.status_code,201,rr.json);rid=rr.json['room_id']
        dev=self.provision(landlord)
        with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET owner_id=NULL WHERE id=:id',id=dev['id'])
        code=self.client.post('/api/v1/ops/devices/'+dev['id']+'/claim-code',json={},headers=self.headers(ops));self.assertEqual(code.status_code,201,code.json)
        claimed=self.client.post('/api/v1/devices/claim',json={'claim_code':code.json['claim_code'],'room_id':rid},headers=self.headers(landlord));self.assertEqual(claimed.status_code,201,claimed.json)
        reuse=self.client.post('/api/v1/devices/claim',json={'claim_code':code.json['claim_code']},headers=self.headers(landlord));self.assertEqual(reuse.status_code,404)
        invite=self.client.post(f'/api/v1/rooms/{rid}/invitations',json={},headers=self.headers(landlord));self.assertEqual(invite.status_code,201,invite.json)
        token=invite.json['invite_link'].split('token=')[1];join=self.client.post('/api/v1/invitations/accept',json={'token':token},headers=self.headers(tenant));self.assertEqual(join.status_code,200,join.json)
        self.assertEqual(self.client.post('/api/v1/invitations/accept',json={'token':token},headers=self.headers(outsider)).status_code,404)
        old_sample=self.envelope(dev,occurred_at_ms=int(datetime.now(timezone.utc).timestamp()*1000)-60000,metrics={'voltage_mv':123000,'current_ma':1000,'real_power_mw':110000,'import_mwh':0,'export_mwh':0});self.assertEqual(self.client.post('/api/v1/device/events',json=old_sample).status_code,200)
        event=self.envelope(dev);self.assertEqual(self.client.post('/api/v1/device/events',json=event).status_code,200);self.drain()
        room=self.client.get(f'/api/v1/buildings/{bid}/rooms',headers=self.headers(landlord)).json['items'][0];self.assertEqual(room['tenant_id'],tenant['id']);self.assertEqual(room['device_id'],dev['id'])
        self.assertEqual(room['monitoring']['power_w'],1150);self.assertEqual(room['monitoring']['voltage_v'],230);self.assertEqual(room['monitoring']['current_a'],5);self.assertTrue(room['monitoring']['fresh']);self.assertNotIn('wallet',room)
        for user in(landlord,tenant):
            context=self.client.get('/api/v1/users/me/context',headers=self.headers(user));self.assertEqual(context.status_code,200,context.json);self.assertIn(dev['id'],[d['id'] for d in context.json['devices']]);self.assertEqual(context.json['devices'][0]['measurement']['value'],1150)
        own_history=self.client.get('/api/v1/users/me/context',headers=self.headers(tenant)).json['electrical_history'];self.assertNotIn(123,[p['voltage'] for p in own_history]);self.assertIn(230,[p['voltage'] for p in own_history])
        self.assertEqual(self.client.get('/api/v1/devices/'+dev['id']+'/events',headers=self.headers(outsider)).status_code,404)
    def test_owner_payment_usage_and_late_readings_journey(self):
        owner=self.user('homeowner');d=self.provision(owner);p=self.payment(owner,d);self.assertEqual(self.signed_webhook(p).status_code,200);self.drain();self.attest(owner,p)
        base=int(datetime.now(timezone.utc).timestamp()*1000)-10000
        for at,counter in[(base,0),(base+4000,1000000),(base+2000,500000),(base+6000,2000000)]:
            env=self.envelope(d,occurred_at_ms=at,metrics={'voltage_mv':230000,'real_power_mw':1000000,'import_mwh':counter});r=self.client.post('/api/v1/device/events',json=env);self.assertEqual(r.status_code,200,r.json);self.drain()
        dashboard=self.client.get('/api/v1/dashboard/homeowner',headers=self.headers(owner));self.assertEqual(dashboard.status_code,200);self.assertEqual(dashboard.json['devices'][0]['wallet']['available_mwh'],3000000);self.assertEqual([p['kwh'] for p in dashboard.json['usage_history']],[1.0,1.0])
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT sum(consumed_mwh) FROM usage_postings WHERE wallet_id=:id',id=d['wallet']['id']),2000000)
            balances=rows(c,"SELECT sum(CASE WHEN direction='debit' THEN amount_kobo ELSE -amount_kobo END) cash,sum(CASE WHEN direction='debit' THEN energy_mwh ELSE -energy_mwh END) energy FROM ledger_entries WHERE wallet_id=:id GROUP BY transaction_id",id=d['wallet']['id'])
            self.assertTrue(all((x['cash'] or 0)==0 and (x['energy'] or 0)==0 for x in balances))
    def test_outage_recovery_tamper_and_protection_are_visible_without_false_confirmation(self):
        owner=self.user('homeowner');d=self.provision(owner)
        for kind in('supply_lost','supply_lost','supply_returned','tamper','protection'):
            env=self.envelope(d,kind);r=self.client.post('/api/v1/device/events',json=env);self.assertEqual(r.status_code,200,r.json);self.drain()
        feed=self.client.get('/api/v1/alerts',headers=self.headers(owner));keys=[x['template_key'] for x in feed.json['items']]
        self.assertEqual(keys.count('supply.lost'),1);self.assertEqual(keys.count('supply.restored'),1);self.assertIn('tamper',keys);self.assertIn('protection',keys)
        context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner)).json['devices'][0]
        self.assertIn('protection',context['relay']['off_reasons']);self.assertIsNone(context['relay']['observed'])
    def test_utility_scoped_signal_review_and_internal_repair_metrics(self):
        owner=self.user('homeowner');d=self.provision(owner);other=self.provision(owner);ops=self.promote(self.user('homeowner'),'internal_ops');utility=self.promote(self.user('homeowner'),'nepa_staff')
        denied=self.client.get('/api/v1/dashboard/utility',headers=self.headers(utility));self.assertEqual(denied.status_code,403)
        with self.app.app_context(),transaction() as c:
            org=one(c,'INSERT INTO organizations(name,subdomain) VALUES(:name,:sub) RETURNING id',name='QA utility',sub='qa-'+uuid.uuid4().hex[:16])
            query(c,"INSERT INTO memberships(user_id,role,organization_id) VALUES(:uid,'nepa_staff',:org)",uid=utility['id'],org=org['id'])
            query(c,'INSERT INTO utility_device_scopes(organization_id,device_id,granted_by) VALUES(:org,:did,:uid)',org=org['id'],did=d['id'],uid=ops['id'])
        for dev in(d,other):self.assertEqual(self.client.post('/api/v1/device/events',json=self.envelope(dev,'tamper')).status_code,200)
        self.drain();view=self.client.get('/api/v1/dashboard/utility',headers=self.headers(utility));self.assertEqual(view.status_code,200,view.json);self.assertEqual([x['id'] for x in view.json['devices']],[d['id']]);self.assertEqual(len(view.json['signals']),1);self.assertFalse(view.json['customer_identity_included'])
        self.assertEqual(self.client.get('/api/v1/ops/summary',headers=self.headers(owner)).status_code,403)
        job=self.client.post('/api/v1/ops/jobs',json={'device_id':d['id'],'kind':'repair'},headers=self.headers(ops));self.assertEqual(job.status_code,201,job.json)
        summary=self.client.get('/api/v1/ops/summary',headers=self.headers(ops));self.assertEqual(summary.status_code,200,summary.json);self.assertIn(job.json['id'],[x['id'] for x in summary.json['jobs']])

    def test_recharge_preserves_protection_until_qualified_device_clearance(self):
        owner=self.user('homeowner');d=self.provision(owner)
        trip=self.envelope(d,'protection');self.assertEqual(self.client.post('/api/v1/device/events',json=trip).status_code,200);self.drain()
        with self.app.app_context(),transaction() as c:query(c,"INSERT INTO off_reasons(device_id,reason,scope) VALUES(:id,'wallet_zero','prepaid')",id=d['id'])
        p=self.payment(owner,d);self.assertEqual(self.signed_webhook(p).status_code,200);self.drain();self.attest(owner,p)
        context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner)).json['devices'][0]
        self.assertIn('protection',context['relay']['off_reasons']);self.assertNotIn('wallet_zero',context['relay']['off_reasons']);self.assertIsNone(context['relay']['observed'])
        unsafe=self.envelope(d,'protection',active=False,stable_duration_ms=1000);self.assertEqual(self.client.post('/api/v1/device/events',json=unsafe).status_code,409)
        safe=self.envelope(d,'protection',active=False,stable_duration_ms=300000);r=self.client.post('/api/v1/device/events',json=safe);self.assertEqual(r.status_code,200,r.json);self.drain()
        context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner)).json['devices'][0];self.assertNotIn('protection',context['relay']['off_reasons']);self.assertIsNone(context['relay']['observed'])
    def test_provider_selection_and_water_launch_gate(self):
        settings=self.settings|{'VTPASS_ELECTRICITY_SERVICES_JSON':json.dumps([{'id':'test-electricity','name':'QA provider A'},{'id':'another-electricity','name':'QA provider B'}])};app=create_app(settings);client=app.test_client()
        options=client.get('/api/v1/public/electricity-providers');self.assertEqual(len(options.json['items']),2)
        self.assertEqual(client.post('/api/v1/meters/validate',json={'meter_number':'004217839011'}).status_code,400)
        r=client.post('/api/v1/meters/validate',json={'meter_number':'004217839011','service_id':'test-electricity'});self.assertEqual(r.status_code,200,r.json);self.assertEqual(r.json['customer_name'],'P*** E*** P***');self.assertNotIn('address',r.json)
        self.assertEqual(client.post('/api/v1/meters/validate',json={'meter_number':'004217839011','service_id':'unapproved-electricity'}).status_code,400)
        self.assertEqual(client.post('/api/v1/payments/quotes',json={'utility_type':'water','amount_kobo':50000},headers={'Idempotency-Key':str(uuid.uuid4())}).status_code,503);app.db_engine.dispose()

    def test_factory_cli_registers_distinct_keys_without_commissioning(self):
        import subprocess,tempfile
        ops=self.promote(self.user('homeowner'),'internal_engineering')
        root=pathlib.Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory(prefix='smartclamp-device-') as tmp:
            output=pathlib.Path(tmp)/'device.json';env={**os.environ,'DATABASE_URL':self.settings['DATABASE_URL'],'DEVICE_HMAC_ENCRYPTION_KEY':self.key.decode()}
            r=subprocess.run([sys.executable,str(root/'tools/provision_device.py'),'--operator-id',ops['id'],'--profile','house_full','--api-origin','https://api.example.test','--output',str(output)],env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,'Factory provisioning command failed');bundle=json.loads(output.read_text());self.assertFalse(bundle['commissioned']);self.assertNotEqual(bundle['telemetry_key_hex'],bundle['command_key_hex']);self.assertEqual(output.stat().st_mode&0o777,0o600)
            d={'id':bundle['device_id'],'key':bytes.fromhex(bundle['telemetry_key_hex']),'boot':secrets.token_hex(16),'seq':0}
            heartbeat=self.client.post('/api/v1/device/events',json=self.envelope(d,'heartbeat'));self.assertEqual(heartbeat.status_code,200,heartbeat.json)
            reading=self.client.post('/api/v1/device/events',json=self.envelope(d));self.assertEqual(reading.status_code,409)

    def test_field_work_assignment_progress_scope_and_recovery(self):
        ops=self.promote(self.user('homeowner'),'internal_ops')
        tech=self.promote(self.user('homeowner'),'installer')
        other=self.promote(self.user('homeowner'),'installer')
        owner=self.user('homeowner');d=self.provision(owner)
        created=self.client.post('/api/v1/ops/jobs',json={'device_id':d['id'],'kind':'repair'},headers=self.headers(ops))
        self.assertEqual(created.status_code,201,created.json);jid=created.json['id'];path='/api/v1/jobs/'+jid
        for u in (owner,tech,other):self.assertEqual(self.client.get(path,headers=self.headers(u)).status_code,404)
        def act(u,action,version,**extra):
            return self.client.post(path+'/actions',json={'action':action,'expected_version':version,'note':'Recorded on the isolated test bench.',**extra},headers=self.headers(u))
        self.assertEqual(act(ops,'assign',1,assignee_id=owner['id']).status_code,422)
        assigned=act(ops,'assign',1,assignee_id=tech['id']);self.assertEqual(assigned.status_code,200,assigned.json)
        self.assertEqual(self.client.get(path,headers=self.headers(other)).status_code,404)
        self.assertEqual(act(tech,'start',1).status_code,409)
        started=act(tech,'start',2);self.assertEqual(started.status_code,200,started.json)
        self.assertEqual(act(tech,'close',3).status_code,409)
        headers=self.headers(tech);body={'action':'submit','expected_version':3,'note':'Documented diagnostic result for operator review.'}
        first=self.client.post(path+'/actions',json=body,headers=headers);self.assertEqual(first.status_code,200,first.json)
        self.assertEqual(self.client.post(path+'/actions',json=body,headers=headers).json,first.json)
        self.assertFalse(first.json['commissioning_available'])
        self.assertEqual(act(ops,'close',4).status_code,200)
        detail=self.client.get(path,headers=self.headers(tech)).json
        self.assertEqual(len(detail['events']),4);self.assertEqual(detail['job']['status'],'closed');self.assertIsNotNone(detail['job']['completed_at'])
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT install_state FROM devices WHERE id=:id',id=d['id']),'commissioned')
            self.assertEqual(scalar(c,'SELECT count(*) FROM notifications WHERE recipient_id=:uid AND dedupe_key LIKE :key',uid=tech['id'],key='job:%'),4)
            self.assertEqual(scalar(c,'SELECT count(*) FROM payouts WHERE earner_id=:uid',uid=tech['id']),0)
        self.assertEqual(act(ops,'reopen',5).status_code,200)
        self.assertEqual(self.client.get(path,headers=self.headers(tech)).status_code,404)
        self.assertEqual(act(ops,'assign',6,assignee_id=other['id']).status_code,200)
        restarted=create_app(self.settings)
        r=restarted.test_client().get(path,headers=self.headers(other));self.assertEqual(r.status_code,200);self.assertEqual(len(r.json['events']),6)
        restarted.db_engine.dispose()

    def test_installation_work_cannot_self_commission_or_close(self):
        ops=self.promote(self.user('homeowner'),'internal_ops');tech=self.promote(self.user('homeowner'),'installer');d=self.provision(self.user('homeowner'))
        with self.app.app_context(),transaction() as c:query(c,"UPDATE devices SET install_state='provisioned',calibration_status='uncalibrated' WHERE id=:id",id=d['id'])
        r=self.client.post('/api/v1/ops/jobs',json={'device_id':d['id'],'kind':'installation'},headers=self.headers(ops));self.assertEqual(r.status_code,201,r.json)
        path='/api/v1/jobs/'+r.json['id']+'/actions'
        for u,action,version,extra in [(ops,'assign',1,{'assignee_id':tech['id']}),(tech,'start',2,{}),(tech,'submit',3,{})]:
            r=self.client.post(path,json={'action':action,'expected_version':version,'note':'The physical qualification remains outstanding.',**extra},headers=self.headers(u));self.assertEqual(r.status_code,200,r.json)
        for action in ('commission','close'):
            r=self.client.post(path,json={'action':action,'expected_version':4,'note':'Cannot substitute for real qualification.'},headers=self.headers(ops));self.assertEqual(r.status_code,409,r.json)
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT install_state FROM devices WHERE id=:id',id=d['id']),'provisioned')
            self.assertEqual(scalar(c,'SELECT count(*) FROM commands WHERE device_id=:id',id=d['id']),0)

    def test_sms_opt_in_durable_acceptance_unknown_and_no_resend(self):
        from app.work import notify
        from app.notifications import process_sms,delivery_time
        u=self.user('homeowner');base=self.settings['PAYSTACK_API_URL']
        settings={'SMS_ENABLED':'true','AT_USERNAME':'test-fixture','AT_API_KEY':'test-key','AT_SENDER_ID':'QA','AT_SMS_URL':base+'/messaging'}
        before={k:self.app.config.get(k) for k in settings};self.app.config.update(settings)
        try:
            with self.app.app_context(),transaction() as c:notify(c,u['id'],'payment.confirmed','Payment test event','test-optout:'+u['id'])
            self.assertEqual(self.client.patch('/api/v1/users/me/preferences',json={'sms_enabled':'true'},headers=self.headers(u)).status_code,400)
            r=self.client.patch('/api/v1/users/me/preferences',json={'sms_enabled':True},headers=self.headers(u));self.assertEqual(r.status_code,200,r.json)
            self.assertTrue(r.json['notification_channels']['sms'])
            start=len(ProviderFixture.sms_requests)
            with self.app.app_context(),transaction() as c:
                for _ in range(2):notify(c,u['id'],'payment.confirmed','A confirmed test payment.','test-accepted:'+u['id'])
                nid=scalar(c,"SELECT id FROM notifications WHERE recipient_id=:id AND channel='sms'",id=u['id'])
            self.drain()
            with self.app.app_context(),transaction() as c:
                n=one(c,'SELECT * FROM notifications WHERE id=:id',id=nid);self.assertEqual(n['status'],'provider_accepted');self.assertEqual(n['attempts'],1)
            self.assertEqual(len(ProviderFixture.sms_requests)-start,1)
            # Neither a browser acknowledgement nor a reclaimed dispatch can claim delivery or send twice.
            self.assertEqual(self.client.post('/api/v1/alerts/'+str(nid)+'/acknowledge',json={},headers=self.headers(u)).status_code,404)
            with self.app.app_context():process_sms(nid)
            self.assertEqual(len(ProviderFixture.sms_requests)-start,1)
            ProviderFixture.sms_mode='unknown'
            with self.app.app_context(),transaction() as c:
                notify(c,u['id'],'payment.confirmed','An uncertain test dispatch.','test-unknown:'+u['id'])
                unknown=scalar(c,"SELECT id FROM notifications WHERE dedupe_key=:key",key='sms:test-unknown:'+u['id'])
            self.drain()
            with self.app.app_context():process_sms(unknown)
            self.assertEqual(len(ProviderFixture.sms_requests)-start,2)
            with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT status FROM notifications WHERE id=:id',id=unknown),'unknown')
            # Lagos 22:00 delays ordinary notifications until 07:00; critical facts bypass quiet hours.
            late=datetime(2026,11,12,21,tzinfo=timezone.utc)
            self.assertEqual(delivery_time('job.updated',late),datetime(2026,11,13,6,tzinfo=timezone.utc))
            self.assertEqual(delivery_time('supply.lost',late),late)
        finally:
            self.app.config.update(before);ProviderFixture.sms_mode='accepted'

    def test_signed_firmware_canary_download_new_boot_and_failure_pause(self):
        import base64,tempfile
        from cryptography.hazmat.primitives.asymmetric import rsa,padding
        from cryptography.hazmat.primitives import serialization,hashes
        from app.protocol import verify
        owner=self.user('homeowner');engineer=self.promote(self.user('homeowner'),'internal_engineering')
        devices=[self.provision(owner) for _ in range(3)]
        for d in devices:
            with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET ota_qualified=true WHERE id=:id',id=d['id'])
        key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        image=bytes([0xE9])+secrets.token_bytes(4095) # Isolated protocol fixture, never a flashable production image.
        secure=secrets.randbelow(2000000000)+1
        body={'profile':'house_full','board':'esp32dev','version':'qa-1','secure_version':secure,'image_base64':base64.b64encode(image).decode()}
        with tempfile.TemporaryDirectory(prefix='smartclamp-ota-') as tmp:
            path=pathlib.Path(tmp)/'signer.pem';path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));path.chmod(0o600)
            previous={k:self.app.config.get(k) for k in ('OTA_ENABLED','OTA_SIGNING_KEY_FILE')}
            self.app.config.update(OTA_ENABLED='true',OTA_SIGNING_KEY_FILE=str(path))
            try:
                endpoint='/api/v1/ops/firmware'
                self.assertEqual(self.client.post(endpoint+'/artifacts',json=body,headers=self.headers(owner)).status_code,403)
                result=self.client.post(endpoint+'/artifacts',json=body,headers=self.headers(engineer));self.assertEqual(result.status_code,201,result.json)
                artifact=result.json['id'];manifest=result.json['manifest']
                key.public_key().verify(base64.b64decode(result.json['signature']),canonical(manifest),padding.PKCS1v15(),hashes.SHA256())
                self.assertEqual(manifest['sha256'],hashlib.sha256(image).hexdigest())
                rollout=self.client.post(endpoint+'/rollouts',json={'artifact_id':artifact,'device_ids':[d['id'] for d in devices]},headers=self.headers(engineer));self.assertEqual(rollout.status_code,201,rollout.json);rid=rollout.json['id']
                def action(name,version):return self.client.post(endpoint+'/rollouts/'+rid+'/actions',json={'action':name,'expected_version':version},headers=self.headers(engineer))
                self.assertEqual(action('advance',1).status_code,409)
                self.assertIsNone(self.client.post('/api/v1/device/poll',json=self.envelope(devices[1],'poll')).json['firmware'])
                d=devices[0];poll=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));self.assertEqual(poll.status_code,200,poll.json)
                offer=verify(poll.json['firmware'],d['command_key']);target=offer['target_id'];self.assertEqual(offer['manifest'],manifest)
                bad=self.client.post('/api/v1/device/firmware/download',json=self.envelope(devices[1],'firmware_download',target_id=target));self.assertEqual(bad.status_code,409)
                self.assertEqual(action('pause',1).status_code,200)
                self.assertEqual(self.client.post('/api/v1/device/firmware/download',json=self.envelope(d,'firmware_download',target_id=target)).status_code,409)
                self.assertEqual(action('resume',2).status_code,200)
                download=self.client.post('/api/v1/device/firmware/download',json=self.envelope(d,'firmware_download',target_id=target));self.assertEqual(download.status_code,200);self.assertEqual(download.data,image)
                def receipt(dev,result,**extra):return self.client.post('/api/v1/device/firmware/receipts',json=self.envelope(dev,'firmware_receipt',target_id=target,result=result,sha256=manifest['sha256'],secure_version=secure,reason_code='qa_protocol_fixture',**extra))
                self.assertEqual(receipt(d,'boot_confirmed',health_ok=True).status_code,409)
                self.assertEqual(receipt(d,'staged').status_code,200)
                self.assertEqual(receipt(d,'boot_confirmed',health_ok=True).status_code,409) # Same boot cannot confirm new code.
                d['boot']=secrets.token_hex(16);d['seq']=0
                r=receipt(d,'boot_confirmed',health_ok=True);self.assertEqual(r.status_code,200,r.json)
                self.assertEqual(action('advance',3).status_code,200)
                d=devices[1];poll=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));target=verify(poll.json['firmware'],d['command_key'])['target_id']
                failure=receipt(d,'failed');self.assertEqual(failure.status_code,200,failure.json)
                overview=self.client.get(endpoint,headers=self.headers(engineer)).json
                rollout=next(r for r in overview['rollouts'] if r['id']==rid);self.assertEqual(rollout['status'],'paused')
                self.assertEqual(action('advance',rollout['version']).status_code,409)
                with self.app.app_context(),transaction() as c:
                    current=one(c,'SELECT firmware_secure_version,firmware_sha256 FROM devices WHERE id=:id',id=devices[0]['id']);self.assertEqual(current['firmware_secure_version'],secure);self.assertEqual(current['firmware_sha256'],manifest['sha256'])
                    self.assertEqual(scalar(c,'SELECT firmware_secure_version FROM devices WHERE id=:id',id=devices[1]['id']),0)
                self.assertEqual(self.client.post(endpoint+'/rollouts',json={'artifact_id':artifact,'device_ids':[devices[0]['id']]},headers=self.headers(engineer)).status_code,409)
            finally:self.app.config.update(previous)

    def test_timestamped_webhook_rotation_replay_and_downgrade_denial(self):
        import time
        u=self.user('homeowner');d=self.provision(u);p=self.payment(u,d)
        raw=json.dumps({'event':'charge.success','data':{'reference':p['provider_reference']}}).encode()
        stamp=str(int(time.time()));secret='whsec_isolated_fixture';old='whsec_previous_fixture'
        def sig(key,t):return hmac.new(key.encode(),t.encode()+b'.'+raw,hashlib.sha512).hexdigest()
        previous={k:self.app.config.get(k) for k in ('PAYSTACK_WEBHOOK_SECRET','PAYSTACK_WEBHOOK_PREVIOUS_SECRET')}
        self.app.config.update(PAYSTACK_WEBHOOK_SECRET=secret,PAYSTACK_WEBHOOK_PREVIOUS_SECRET=old)
        try:
            self.assertEqual(self.signed_webhook(p).status_code,401) # No downgrade once current signing mode is configured.
            stale=str(int(stamp)-301)
            header=f't={stale},v1=whk_qa:{sig(secret,stale)}'
            self.assertEqual(self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'Paystack-Signature':header}).status_code,401)
            header=f't={stamp},v1=whk_new:'+('0'*128)+f',v1=whk_old:{sig(old,stamp)}'
            good=self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'Paystack-Signature':header});self.assertEqual(good.status_code,200,good.json)
            self.assertEqual(self.client.post('/api/v1/webhooks/payment',data=raw+b' ',content_type='application/json',headers={'Paystack-Signature':header}).status_code,401)
            self.assertEqual(self.client.post('/api/v1/webhooks/payment',data=raw,content_type='application/json',headers={'Paystack-Signature':header+',t='+stamp}).status_code,401)
        finally:self.app.config.update(previous)

    def test_actual_vended_units_replace_estimate_without_duplicate_credit_and_cost_residual(self):
        owner=self.user('homeowner');d=self.provision(owner);p=self.payment(owner,d)
        ProviderFixture.vend_units='4.75 kWh'
        self.assertEqual(self.signed_webhook(p).status_code,200);self.drain();self.attest(owner,p)
        with self.app.app_context(),transaction() as c:
            w=one(c,'SELECT * FROM wallets WHERE id=:id',id=d['wallet']['id']);self.assertEqual(w['available_mwh'],4750000);self.assertEqual(w['reserved_mwh'],0)
            actual=one(c,'SELECT units_mwh,delivered_units_mwh FROM payments WHERE id=:id',id=p['id']);self.assertEqual(actual['units_mwh'],5000000);self.assertEqual(actual['delivered_units_mwh'],4750000)
        base=int(datetime.now(timezone.utc).timestamp()*1000)-10000
        for counter,at in [(0,base),(2375000,base+1000),(4750000,base+2000)]:
            r=self.client.post('/api/v1/device/events',json=self.envelope(d,occurred_at_ms=at,metrics={'voltage_mv':230000,'import_mwh':counter}));self.assertEqual(r.status_code,200,r.json);self.drain()
        with self.app.app_context(),transaction() as c:
            w=one(c,'SELECT available_mwh,available_kobo FROM wallets WHERE id=:id',id=d['wallet']['id']);self.assertEqual(w['available_mwh'],0);self.assertEqual(w['available_kobo'],0)
            self.assertEqual(scalar(c,'SELECT count(*) FROM energy_credit_lots WHERE payment_id=:id',id=p['id']),1)
        self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
    def test_missing_actual_units_remain_reserved_and_requery_same_vend(self):
        owner=self.user('homeowner');d=self.provision(owner);p=self.payment(owner,d);ProviderFixture.vend_units='unknown';before=len(ProviderFixture.vend_requests)
        self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
            self.assertIsNone(scalar(c,'SELECT delivered_units_mwh FROM payments WHERE id=:id',id=p['id']))
            query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='payment_verified' AND payload->>'payment_id'=:id",id=str(p['id']))
        ProviderFixture.vend_units='4.9 kWh';self.drain();self.attest(owner,p)
        self.assertEqual(ProviderFixture.vend_requests[before],ProviderFixture.vend_requests[before+1])
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),4900000)

    def test_standalone_meter_purchase_without_smartclamp_or_fabricated_meter_balance(self):
        owner=self.user('homeowner');stranger=self.user('homeowner');service='qa-'+uuid.uuid4().hex[:12]
        previous=self.app.config.get('VTPASS_ELECTRICITY_SERVICE_ID');self.app.config['VTPASS_ELECTRICITY_SERVICE_ID']=service
        try:
            r=self.client.post('/api/v1/meters/link',json={'meter_number':'001234567890','service_id':service},headers=self.headers(owner));self.assertEqual(r.status_code,201,r.json)
            linked=r.json['id'];wallets=self.client.get('/api/v1/wallets',headers=self.headers(owner)).json['items'];self.assertEqual(len(wallets),1)
            wallet=wallets[0];self.assertEqual(wallet['balance_kind'],'meter_purchases');self.assertIsNone(wallet['device_id']);self.assertEqual(wallet['meter_hint'],'7890')
            self.assertEqual(self.client.post('/api/v1/payments/quotes',json={'destination_token':wallet['payment_token'],'amount_kobo':50000},headers=self.headers(owner)).status_code,503)
            with self.app.app_context(),transaction() as c:query(c,'INSERT INTO tariffs(provider,version,effective_from,day_rate_kobo_per_kwh) VALUES(:service,:version,now(),10000)',service=service,version='tariff-'+service)
            p=self.payment(owner,{'wallet':wallet});ProviderFixture.token='00000000000000000004';self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
            confirm=self.client.post('/api/v1/payments/'+str(p['id'])+'/confirm-meter-entry',json={'confirmed':True},headers=self.headers(owner));self.assertEqual(confirm.status_code,200,confirm.json)
            self.assertEqual(self.client.get('/api/v1/wallets',headers=self.headers(stranger)).json['items'],[])
            self.assertEqual(self.client.get('/api/v1/wallets/'+wallet['id']+'/ledger',headers=self.headers(stranger)).status_code,404)
            self.assertEqual(self.client.get('/api/v1/wallets/'+wallet['id']+'/ledger',headers=self.headers(owner)).status_code,200)
            context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner)).json;self.assertEqual(context['devices'],[])
            with self.app.app_context(),transaction() as c:
                self.assertEqual(scalar(c,'SELECT status FROM linked_meters WHERE id=:id',id=linked),'pending')
                self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=wallet['id']),5000000)
        finally:self.app.config['VTPASS_ELECTRICITY_SERVICE_ID']=previous

    def test_central_meter_configuration_keeps_room_credit_private_and_pins_vend_destination(self):
        owner=self.user('landlord');ops=self.promote(self.user('homeowner'),'internal_ops')
        service='qa-'+uuid.uuid4().hex[:12];previous=self.app.config.get('VTPASS_ELECTRICITY_SERVICE_ID');self.app.config['VTPASS_ELECTRICITY_SERVICE_ID']=service
        try:
            b=self.client.post('/api/v1/buildings',json={'name':'Shared meter pilot','address':'Isolated QA','meter_type':'with_meter'},headers=self.headers(owner));self.assertEqual(b.status_code,201,b.json);bid=b.json['building_id']
            meter=self.client.post('/api/v1/meters/link',json={'meter_number':'004444444444','service_id':service},headers=self.headers(owner));self.assertEqual(meter.status_code,201,meter.json)
            with self.app.app_context(),transaction() as c:query(c,'INSERT INTO tariffs(provider,version,effective_from,day_rate_kobo_per_kwh) VALUES(:service,:version,now(),10000)',service=service,version='tariff-'+service)
            endpoint='/api/v1/ops/buildings/'+bid+'/payment-destination';body={'linked_meter_id':meter.json['id'],'tariff_version':'tariff-'+service}
            self.assertEqual(self.client.post(endpoint,json=body,headers=self.headers(owner)).status_code,403)
            self.assertEqual(self.client.post(endpoint,json=body,headers=self.headers(ops)).status_code,201)
            self.assertEqual(self.client.post(endpoint,json=body,headers=self.headers(ops)).status_code,409)
            room_devices=[]
            for label in ('Room A','Room B'):
                r=self.client.post('/api/v1/buildings/'+bid+'/rooms',json={'label':label},headers=self.headers(owner));self.assertEqual(r.status_code,201,r.json)
                rid=r.json['room_id'];d=self.provision(owner)
                with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET owner_id=NULL WHERE id=:id',id=d['id'])
                claim=self.client.post('/api/v1/ops/devices/'+d['id']+'/claim-code',json={},headers=self.headers(ops));self.assertEqual(claim.status_code,201,claim.json)
                linked=self.client.post('/api/v1/devices/claim',json={'claim_code':claim.json['claim_code'],'room_id':rid},headers=self.headers(owner));self.assertEqual(linked.status_code,201,linked.json)
                with self.app.app_context(),transaction() as c:
                    self.assertEqual(str(scalar(c,'SELECT linked_meter_id FROM devices WHERE id=:id',id=d['id'])),meter.json['id'])
                    d['wallet']=dict(one(c,'SELECT * FROM wallets WHERE device_id=:id',id=d['id']))
                room_devices.append(d)
            p=self.payment(owner,room_devices[0])
            # A later association change must not redirect the already-quoted meter purchase.
            with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET linked_meter_id=NULL WHERE id=:id',id=room_devices[0]['id'])
            before=len(ProviderFixture.vend_requests);self.assertEqual(self.signed_webhook(p).status_code,200);self.drain();self.attest(owner,p)
            request_id=ProviderFixture.vend_requests[before];self.assertEqual(ProviderFixture.vend_records[request_id]['billersCode'],'004444444444')
            with self.app.app_context(),transaction() as c:
                self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=room_devices[0]['wallet']['id']),5000000)
                self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=room_devices[1]['wallet']['id']),0)
        finally:self.app.config['VTPASS_ELECTRICITY_SERVICE_ID']=previous
    def test_signed_reports_freeze_observations_export_exact_bytes_and_revoke_sharing(self):
        import base64,tempfile
        from cryptography.hazmat.primitives.asymmetric import rsa,padding
        from cryptography.hazmat.primitives import serialization,hashes
        owner=self.user('homeowner');stranger=self.user('homeowner');d=self.provision(owner)
        today=datetime.now(timezone.utc).date();start=today-timedelta(days=2);end=today
        at=int(datetime.combine(start,datetime.min.time(),tzinfo=timezone.utc).timestamp()*1000)+3600000
        for counter,offset in [(0,0),(1000000,60000)]:
            response=self.client.post('/api/v1/device/events',json=self.envelope(d,occurred_at_ms=at+offset,metrics={'voltage_mv':230000,'import_mwh':counter}));self.assertEqual(response.status_code,200,response.json);self.drain()
        key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        with tempfile.TemporaryDirectory(prefix='smartclamp-report-') as tmp:
            path=pathlib.Path(tmp)/'report.pem';path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));path.chmod(0o600)
            previous=self.app.config.get('REPORT_SIGNING_KEY_FILE');self.app.config['REPORT_SIGNING_KEY_FILE']=str(path)
            try:
                r=self.client.post('/api/v1/reports',json={'device_id':d['id'],'period_start':start.isoformat(),'period_end':end.isoformat()},headers=self.headers(owner));self.assertEqual(r.status_code,201,r.json)
                rid=r.json['id'];token=r.json['share_path'].split('/')[-1]
                report=self.client.get('/api/v1/reports/'+rid,headers=self.headers(owner));self.assertEqual(report.status_code,200,report.json);original=report.json
                self.assertEqual(original['environment'],'isolated_qa');self.assertEqual(original['snapshot']['environment'],'isolated_qa');self.assertTrue(original['signature_valid']);self.assertEqual(original['snapshot']['measured_consumption_mwh'],1000000);self.assertEqual(len(original['snapshot']['readings']),2)
                raw=base64.b64decode(original['canonical_base64']);key.public_key().verify(base64.b64decode(original['signature']),raw,padding.PKCS1v15(),hashes.SHA256())
                self.assertEqual(hashlib.sha256(raw).hexdigest(),original['sha256']);self.assertNotIn(owner['phone'],raw.decode())
                self.assertEqual(self.client.get('/api/v1/reports/'+rid,headers=self.headers(stranger)).status_code,404)
                self.assertEqual(self.client.get('/api/v1/reports',headers=self.headers(stranger)).json['items'],[])
                self.assertEqual(self.client.get('/api/v1/public/reports/'+token).status_code,200)
                later=self.client.post('/api/v1/device/events',json=self.envelope(d,occurred_at_ms=at+120000,metrics={'voltage_mv':230000,'import_mwh':2000000}));self.assertEqual(later.status_code,200,later.json);self.drain()
                self.assertEqual(self.client.get('/api/v1/reports/'+rid,headers=self.headers(owner)).json['canonical_base64'],original['canonical_base64'])
                exported=self.client.post('/api/v1/reports/'+rid+'/exports',json={},headers=self.headers(owner));self.assertEqual(exported.status_code,201,exported.json)
                download=self.client.get('/api/v1'+exported.json['download_path'],headers=self.headers(owner));self.assertEqual(download.status_code,200);self.assertEqual(hashlib.sha256(download.data).hexdigest(),exported.json['sha256']);self.assertEqual(len(download.data.decode().splitlines()),3)
                self.assertEqual(self.client.get('/api/v1'+exported.json['download_path'],headers=self.headers(stranger)).status_code,404)
                self.assertEqual(self.client.post('/api/v1/reports/'+rid+'/revoke',json={},headers=self.headers(owner)).status_code,200)
                self.assertEqual(self.client.get('/api/v1/public/reports/'+token).status_code,404)
                restarted=create_app(self.settings);saved=restarted.test_client().get('/api/v1/reports/'+rid,headers=self.headers(owner));self.assertEqual(saved.status_code,200);self.assertTrue(saved.json['revoked']);self.assertEqual(saved.json['sha256'],original['sha256']);restarted.db_engine.dispose()
            finally:self.app.config['REPORT_SIGNING_KEY_FILE']=previous

    def test_delayed_timely_relay_receipt_does_not_overwrite_newer_feedback(self):
        owner=self.user('homeowner');d=self.provision(owner);cid=str(uuid.uuid4())
        now=datetime.now(timezone.utc);issued=now-timedelta(minutes=5);expires=issued+timedelta(seconds=120);observed=issued+timedelta(seconds=5)
        with self.app.app_context(),transaction() as c:
            query(c,"INSERT INTO commands(device_id,command_id,seq,key_epoch,config_epoch,policy_epoch,issued_at,expires_at,on_state,reason,authorization_ref,requester_id,status,signed_envelope) VALUES(:did,:cid,1,1,1,1,:issued,:expires,false,'user_manual','qa-only',:uid,'expired','{}'::jsonb)",did=d['id'],cid=cid,issued=issued,expires=expires,uid=owner['id'])
            query(c,'UPDATE devices SET relay_observed=true,relay_observed_at=:now WHERE id=:id',id=d['id'],now=now)
        envelope=self.envelope(d,'command_receipt',command_id=cid,command_seq=1,result='applied',observed_on=False,observed_at_ms=int(observed.timestamp()*1000))
        r=self.client.post('/api/v1/device/receipts',json=envelope);self.assertEqual(r.status_code,200,r.json)
        self.assertEqual(self.client.post('/api/v1/device/receipts',json=envelope).json,r.json)
        with self.app.app_context(),transaction() as c:
            self.assertTrue(scalar(c,'SELECT relay_observed FROM devices WHERE id=:id',id=d['id']))
            self.assertEqual(scalar(c,'SELECT status FROM commands WHERE command_id=:id',id=cid),'applied')
        invalid=self.envelope(d,'command_receipt',command_id=cid,command_seq=1,result='applied',observed_on=False,observed_at_ms=int(now.timestamp()*1000))
        self.assertEqual(self.client.post('/api/v1/device/receipts',json=invalid).status_code,400)

    def test_delivered_prepaid_vend_without_token_never_releases_room_credit(self):
        owner=self.user('homeowner');d=self.provision(owner);p=self.payment(owner,d);ProviderFixture.omit_token=True
        self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
            self.assertEqual(scalar(c,'SELECT credit_state FROM payments WHERE id=:id',id=p['id']),'reserved')
            query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='payment_verified' AND payload->>'payment_id'=:id",id=str(p['id']))
        ProviderFixture.omit_token=False;self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT vending_state FROM payments WHERE id=:id',id=p['id']),'token_pending_entry')
            self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
        self.attest(owner,p)
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),5000000)

    def test_lost_initialization_response_and_webhook_recover_same_payment_without_second_charge(self):
        owner=self.user('homeowner');d=self.provision(owner);ProviderFixture.init_mode='disconnect'
        start=ProviderFixture.initializations;p=self.payment(owner,d);self.assertEqual(p['payment_state'],'unknown')
        again=self.client.post('/api/v1/payments/checkout',json={'quote_id':str(p['quote_id']),'payer_email':'qa@example.test','return_path':'/payments/return'},headers=self.headers(owner));self.assertEqual(again.status_code,202,again.json);self.assertEqual(again.json['id'],str(p['id']))
        self.assertEqual(ProviderFixture.initializations-start,1)
        with self.app.app_context(),transaction() as c:query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='payment_reconcile' AND payload->>'payment_id'=:id",id=str(p['id']))
        before=ProviderFixture.vends;self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT payment_state FROM payments WHERE id=:id',id=p['id']),'verified')
            self.assertEqual(scalar(c,'SELECT vending_state FROM payments WHERE id=:id',id=p['id']),'token_pending_entry')
            self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
        self.attest(owner,p)
        self.assertEqual(self.signed_webhook(p).status_code,200);self.drain()
        self.assertEqual(ProviderFixture.vends-before,1);self.assertEqual(ProviderFixture.initializations-start,1)
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT count(*) FROM ledger_transactions WHERE provider_reference=:ref',ref='money:'+p['provider_reference']),1)
            self.assertEqual(scalar(c,'SELECT available_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),5000000)

    def test_provider_requery_keeps_pending_unknown_and_only_closes_confirmed_failure(self):
        owner=self.user('homeowner');d=self.provision(owner);ProviderFixture.init_mode='pending';p=self.payment(owner,d)
        with self.app.app_context(),transaction() as c:query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='payment_reconcile' AND payload->>'payment_id'=:id",id=str(p['id']))
        self.drain()
        with self.app.app_context(),transaction() as c:
            self.assertEqual(scalar(c,'SELECT payment_state FROM payments WHERE id=:id',id=p['id']),'pending')
            self.assertEqual(scalar(c,'SELECT reserved_mwh FROM wallets WHERE id=:id',id=d['wallet']['id']),0)
            query(c,"UPDATE outbox SET next_attempt_at=now() WHERE event_type='payment_reconcile' AND payload->>'payment_id'=:id",id=str(p['id']))
        ProviderFixture.records[p['provider_reference']]['status']='failed';self.drain()
        status=self.client.get('/api/v1/payments/'+str(p['id']),headers=self.headers(owner));self.assertEqual(status.json['payment_state'],'failed');self.assertEqual(status.json['credit_state'],'none')
        again=self.client.post('/api/v1/payments/checkout',json={'quote_id':str(p['quote_id']),'payer_email':'qa@example.test','return_path':'/payments/return'},headers=self.headers(owner));self.assertEqual(again.status_code,202,again.json);self.assertIsNone(again.json['checkout_url']);self.assertEqual(again.json['status'],'failed')

    def test_existing_checkout_recovery_works_after_original_quote_expired(self):
        owner=self.user('homeowner');d=self.provision(owner);qid=str(uuid.uuid4());pid=str(uuid.uuid4());reference='SC_QA_'+uuid.uuid4().hex
        with self.app.app_context(),transaction() as c:
            query(c,"INSERT INTO quotes(id,wallet_id,destination_token,amount_kobo,wallet_value_kobo,markup_kobo,fee_kobo,units_mwh,tariff_version,created_at,expires_at) VALUES(:id,:wallet,:dest,50000,50000,0,0,5000000,:rate,now()-interval '16 minutes',now()-interval '1 minute')",id=qid,wallet=d['wallet']['id'],dest=d['wallet']['payment_token'],rate=d['wallet']['tariff_version'])
            query(c,"INSERT INTO payments(id,quote_id,payer_id,provider_reference,status_token,payment_state,amount_kobo,units_mwh) VALUES(:id,:quote,:uid,:ref,:token,'unknown',50000,5000000)",id=pid,quote=qid,uid=owner['id'],ref=reference,token=secrets.token_urlsafe(32))
        before=ProviderFixture.initializations
        recovered=self.client.post('/api/v1/payments/checkout',json={'quote_id':qid,'payer_email':'qa@example.test','return_path':'/payments/return'},headers=self.headers(owner));self.assertEqual(recovered.status_code,202,recovered.json);self.assertEqual(recovered.json['id'],pid);self.assertEqual(recovered.json['status'],'unknown');self.assertEqual(ProviderFixture.initializations,before)

    def test_signed_prepaid_ceiling_uses_funded_lots_not_stale_cloud_balance(self):
        from app.protocol import verify
        owner=self.user('homeowner');d=self.provision(owner)
        self.assertIsNone(self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll')).json['prepaid_policy'])
        with self.app.app_context(),transaction() as c:
            query(c,'UPDATE devices SET prepaid_enforced=true,persistent_counter_qualified=true,prepaid_policy_qualified=true,prepaid_anchor_mwh=100,meter_counter_epoch=1 WHERE id=:id',id=d['id'])
        empty=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));self.assertEqual(empty.status_code,200,empty.json)
        initial=verify(empty.json['prepaid_policy'],d['command_key']);self.assertEqual(initial['ceiling_mwh'],100);self.assertEqual(initial['funded_mwh'],0)
        p=self.payment(owner,d);self.assertEqual(self.signed_webhook(p).status_code,200);self.drain();self.attest(owner,p)
        poll=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));grant=verify(poll.json['prepaid_policy'],d['command_key']);self.assertEqual(grant['ceiling_mwh'],5000100);self.assertGreater(grant['policy_seq'],initial['policy_seq'])
        repeated=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));again=verify(repeated.json['prepaid_policy'],d['command_key']);self.assertEqual(again['policy_seq'],grant['policy_seq']);self.assertEqual(again['body_sha256'],grant['body_sha256']);self.assertNotEqual(again['request_seq'],grant['request_seq'])
        # A wrong/missing counter epoch cannot install the allowance.
        invalid=self.envelope(d,'prepaid_policy_receipt',policy_id=grant['policy_id'],policy_seq=grant['policy_seq'],body_sha256=grant['body_sha256'],result='accepted',reason_code='durable_policy_installed',import_mwh=100,counter_epoch=2)
        self.assertEqual(self.client.post('/api/v1/device/prepaid-policy/receipts',json=invalid).status_code,409)
        accepted=self.envelope(d,'prepaid_policy_receipt',policy_id=grant['policy_id'],policy_seq=grant['policy_seq'],body_sha256=grant['body_sha256'],result='accepted',reason_code='durable_policy_installed',import_mwh=100,counter_epoch=1)
        r=self.client.post('/api/v1/device/prepaid-policy/receipts',json=accepted);self.assertEqual(r.status_code,200,r.json)
        self.assertEqual(self.client.post('/api/v1/device/prepaid-policy/receipts',json=accepted).json,r.json)
        detail=self.client.get('/api/v1/devices/'+d['id'],headers=self.headers(owner));self.assertEqual(detail.json['prepaid_policy']['status'],'accepted');self.assertFalse(detail.json['prepaid_policy']['physical_cutoff_confirmed'])
        with self.app.app_context(),transaction() as c:
            # Delayed cloud accounting cannot manufacture another allowance.
            query(c,'UPDATE wallets SET available_mwh=999999999 WHERE id=:id',id=d['wallet']['id'])
            self.assertIsNone(scalar(c,'SELECT relay_observed FROM devices WHERE id=:id',id=d['id']))
        after=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));fixed=verify(after.json['prepaid_policy'],d['command_key']);self.assertEqual(fixed['ceiling_mwh'],5000100);self.assertEqual(fixed['policy_seq'],grant['policy_seq'])

    def test_unqualified_commissioning_policy_rejection_is_visible_without_claimed_cutoff(self):
        from app.protocol import verify
        owner=self.user('homeowner');d=self.provision(owner)
        with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET prepaid_enforced=true,persistent_counter_qualified=true,prepaid_policy_qualified=true,prepaid_anchor_mwh=0 WHERE id=:id',id=d['id'])
        poll=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll'));grant=verify(poll.json['prepaid_policy'],d['command_key'])
        rejected=self.envelope(d,'prepaid_policy_receipt',policy_id=grant['policy_id'],policy_seq=grant['policy_seq'],body_sha256=grant['body_sha256'],result='rejected',reason_code='hardware_unqualified',import_mwh=None,counter_epoch=1)
        r=self.client.post('/api/v1/device/prepaid-policy/receipts',json=rejected);self.assertEqual(r.status_code,200,r.json)
        view=self.client.get('/api/v1/devices/'+d['id'],headers=self.headers(owner));self.assertEqual(view.json['prepaid_policy']['status'],'rejected');self.assertFalse(view.json['prepaid_policy']['physical_cutoff_confirmed'])
        with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM commands WHERE device_id=:id',id=d['id']),0)

    def test_landlord_cannot_manually_cut_resident_power_and_controls_are_explicit(self):
        from app.live_devices import issue_command
        from app.db import DomainError
        owner=self.user('landlord');d=self.provision(owner)
        with self.app.app_context(),transaction() as c:
            actor=dict(one(c,'SELECT * FROM profiles WHERE id=:id',id=owner['id']))
            with self.assertRaises(DomainError) as denied:issue_command(c,actor,d['id'],False,'not-an-authority')
            self.assertEqual(denied.exception.code,'resident_control_required')
            self.assertEqual(scalar(c,'SELECT count(*) FROM commands WHERE device_id=:id',id=d['id']),0)
        context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner)).json
        self.assertFalse(context['devices'][0]['controls']['can_request']);self.assertNotIn('relay_toggle',context['allowed_actions'])

if __name__=='__main__':unittest.main()
