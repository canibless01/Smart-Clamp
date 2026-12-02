"""Actual PostgreSQL counters, concurrent workers and safe retry semantics."""
import secrets
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from test_api import LiveIntegration
from app.db import transaction,query,rows,DomainError
class AuthLimits(LiveIntegration):
 def setUp(self):
  super().setUp();self.saved=dict(self.app.config)
  self.app.config.update(AUTH_RATE_LIMIT_SECRET=secrets.token_hex(32),AUTH_RATE_LOGIN_NETWORK='3',AUTH_RATE_LOGIN_CONTACT='2')
 def tearDown(self):
  self.app.config.clear();self.app.config.update(self.saved)
 def reject(self,*args,**kwargs):raise DomainError('unauthorized','Invalid credentials.',401)
 def login(self,email='private@example.test',address='192.0.2.10',headers=None):
  with self.app.test_client() as c:return c.post('/api/v1/auth/login',json={'email':email,'password':'never-store-this-password'},environ_base={'REMOTE_ADDR':address},headers=headers or {})
 def test_shared_contact_limit_retry_expiry_and_no_raw_identifiers(self):
  with patch('app.live_auth.auth_request',side_effect=self.reject) as provider:
   self.assertEqual(self.login().status_code,401)
   self.assertEqual(self.login(address='192.0.2.11').status_code,401)
   denied=self.login(address='192.0.2.12');self.assertEqual(denied.status_code,429)
   self.assertTrue(1<=int(denied.headers['Retry-After'])<=60);self.assertEqual(provider.call_count,2)
   with self.app.app_context(),transaction() as c:
    records=rows(c,'SELECT * FROM auth_rate_buckets');text=str(records)
    for raw in ['private@example.test','192.0.2.10','never-store-this-password']:self.assertNotIn(raw,text)
    query(c,"UPDATE auth_rate_buckets SET window_start=now()-interval '2 minutes',expires_at=now()-interval '1 minute'")
   self.assertEqual(self.login().status_code,401)
 def test_atomic_network_limit_and_forwarded_header_is_not_authority(self):
  self.app.config.update(AUTH_RATE_LOGIN_NETWORK='4',AUTH_RATE_LOGIN_CONTACT='100')
  with patch('app.live_auth.auth_request',side_effect=self.reject):
   def attempt(i):return self.login(email=f'person{i}@example.test',headers={'X-Forwarded-For':f'198.51.100.{i+1}'}).status_code
   with ThreadPoolExecutor(max_workers=8) as pool:codes=list(pool.map(attempt,range(16)))
  self.assertEqual(codes.count(401),4);self.assertEqual(codes.count(429),12)
 def test_missing_secret_fails_closed_logout_stays_available(self):
  self.app.config.pop('AUTH_RATE_LIMIT_SECRET')
  self.assertEqual(self.login().status_code,503)
  response=self.client.post('/api/v1/auth/logout');self.assertEqual(response.status_code,401)
 def test_auth_read_limits_and_explicit_trusted_ingress(self):
  self.app.config['AUTH_RATE_READ_NETWORK']='1'
  with patch('app.live_auth.auth_request',return_value={'external':{}}):
   self.assertEqual(self.client.get('/api/v1/auth/options').status_code,200)
   self.assertEqual(self.client.get('/api/v1/auth/options').status_code,429)
  from app import create_app
  proxy=create_app({**self.app.config,'TRUSTED_PROXY_HOPS':'1','AUTH_RATE_LOGIN_NETWORK':'2','AUTH_RATE_LOGIN_CONTACT':'100'})
  try:
   with patch('app.live_auth.auth_request',side_effect=self.reject),proxy.test_client() as client:
    codes=[]
    for i in range(3):
     r=client.post('/api/v1/auth/login',json={'email':f'proxy{i}@example.test','password':'private'},headers={'X-Forwarded-For':f'192.0.2.{i+1}, 198.51.100.80'})
     codes.append(r.status_code)
    self.assertEqual(codes,[401,401,429])
    self.assertEqual(client.post('/api/v1/auth/login',json={'email':'new@example.test','password':'private'},headers={'X-Forwarded-For':'198.51.100.81'}).status_code,401)
  finally:proxy.db_engine.dispose()
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(AuthLimits,name,None)
del LiveIntegration
