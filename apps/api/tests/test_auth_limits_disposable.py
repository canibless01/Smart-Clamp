"""Real PostgreSQL counters and HTTP middleware, with a stubbed upstream Auth provider.
Only run against an explicitly disposable PostgreSQL URL; each run uses a random schema.
"""
import os,secrets,unittest,uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from sqlalchemy import create_engine,event,text
from app import create_app
from app.db import DomainError

@unittest.skipUnless(os.environ.get('SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'),'disposable PostgreSQL URL not supplied')
class AuthLimitsDisposable(unittest.TestCase):
 def setUp(self):
  url=os.environ['SMARTCLAMP_INTEGRITY_TEST_DATABASE_URL'];url=url.replace('postgresql://','postgresql+psycopg://',1)
  self.engine=create_engine(url);self.schema='qa_auth_'+uuid.uuid4().hex
  with self.engine.begin() as c:
   c.execute(text('CREATE SCHEMA '+self.schema))
   c.execute(text('CREATE TABLE '+self.schema+'.auth_rate_buckets (bucket_hash text PRIMARY KEY,window_start timestamptz NOT NULL,attempts integer NOT NULL CHECK(attempts BETWEEN 1 AND 10001),expires_at timestamptz NOT NULL)'))
  self.app=create_app({'DATABASE_URL':url,'TESTING':True,'AUTH_RATE_LIMIT_SECRET':secrets.token_hex(32),'AUTH_RATE_LOGIN_NETWORK':'4','AUTH_RATE_LOGIN_CONTACT':'100','SUPABASE_ANON_KEY':'test-only','SUPABASE_URL':'https://auth.example.invalid'})
  @event.listens_for(self.app.db_engine,'connect')
  def scope(connection,record):
   with connection.cursor() as cur:cur.execute('SET search_path TO '+self.schema)
  self.addCleanup(self.cleanup)
 def cleanup(self):
  self.app.db_engine.dispose()
  with self.engine.begin() as c:c.execute(text('DROP SCHEMA '+self.schema+' CASCADE'))
  self.engine.dispose()
 def login(self,i):
  with self.app.test_client() as client:return client.post('/api/v1/auth/login',json={'email':f'private{i}@example.test','password':'not-persisted'},environ_base={'REMOTE_ADDR':'192.0.2.10'},headers={'X-Forwarded-For':f'198.51.100.{i+1}'})
 def test_atomic_cap_and_private_identifiers(self):
  with patch('app.live_auth.auth_request',side_effect=DomainError('unauthorized','Invalid credentials.',401)) as provider:
   with ThreadPoolExecutor(max_workers=8) as pool:responses=list(pool.map(self.login,range(12)))
  self.assertEqual(sum(r.status_code==401 for r in responses),4)
  self.assertEqual(sum(r.status_code==429 for r in responses),8);self.assertEqual(provider.call_count,4)
  for r in responses:
   if r.status_code==429:self.assertTrue(1<=int(r.headers['Retry-After'])<=60);self.assertIn('not permanently locked',r.json['message'])
  with self.engine.connect() as c:
   data=str(c.execute(text('SELECT * FROM '+self.schema+'.auth_rate_buckets')).all())
  for secret in ['private','example.test','192.0.2.10','not-persisted']:self.assertNotIn(secret,data)
 def test_shared_contact_retry_and_window_expiry(self):
  self.app.config['AUTH_RATE_LOGIN_CONTACT']='2'
  def attempt(ip):
   with self.app.test_client() as client:return client.post('/api/v1/auth/login',json={'email':'same@example.test','password':'test'},environ_base={'REMOTE_ADDR':ip})
  with patch('app.live_auth.auth_request',side_effect=DomainError('unauthorized','Invalid credentials.',401)):
   self.assertEqual(attempt('192.0.2.1').status_code,401);self.assertEqual(attempt('192.0.2.2').status_code,401)
   r=attempt('192.0.2.3');self.assertEqual(r.status_code,429);self.assertIn('Retry-After',r.headers)
   with self.engine.begin() as c:c.execute(text("UPDATE "+self.schema+".auth_rate_buckets SET window_start=now()-interval '2 minutes',expires_at=now()-interval '1 minute'"))
   self.assertEqual(attempt('192.0.2.4').status_code,401)
 def test_provider_rate_limit_remains_429_with_retry(self):
  class Response:
   status_code=429;headers={'Retry-After':'17'}
  with patch('app.providers.requests.request',return_value=Response()):
   r=self.login(1)
  self.assertEqual(r.status_code,429);self.assertEqual(r.json['code'],'provider_rate_limited');self.assertEqual(r.headers['Retry-After'],'17')
 def test_missing_secret_fails_closed_without_provider_call(self):
  self.app.config['AUTH_RATE_LIMIT_SECRET']=''
  with patch('app.live_auth.auth_request') as provider:r=self.login(1)
  self.assertEqual(r.status_code,503);self.assertEqual(r.json['code'],'auth_security_unavailable');provider.assert_not_called()
