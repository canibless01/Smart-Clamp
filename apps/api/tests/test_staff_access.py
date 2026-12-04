import base64,json,time
from test_api import LiveIntegration
from app.db import transaction,one,query,scalar,DomainError
from app.staff_access import bootstrap,change_role,recent_auth
class StaffAccess(LiveIntegration):
 def test_staff_changes_require_current_superadmin_consent_and_fresh_expected_role(self):
  owner=self.promote(self.user('homeowner'),'internal_superadmin');target=self.user('homeowner');other=self.user('homeowner');path='/api/v1/ops/staff/'+target['id']+'/role';body={'expected_role':'homeowner','role':'installer','reason':'Reviewed installer identity for isolated QA.','confirmed':True}
  self.assertEqual(self.client.get('/api/v1/ops/staff',headers=self.headers(other)).status_code,403)
  self.assertEqual(self.client.post(path,json=body,headers=self.headers(other)).status_code,403)
  self.assertEqual(self.client.post(path,json={**body,'confirmed':False},headers=self.headers(owner)).status_code,400)
  result=self.client.post(path,json=body,headers=self.headers(owner));self.assertEqual(result.status_code,200,result.json)
  self.assertEqual(self.client.post(path,json={**body,'role':'internal_support'},headers=self.headers(owner)).status_code,409)
  self.assertEqual(self.client.get('/api/v1/users/me/context',headers=self.headers(target)).json['authorized_context']['role'],'installer')
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,"SELECT count(*) FROM audit_log WHERE action='staff_role_changed' AND target_id=:id",id=target['id']),1)
 def test_first_admin_bootstrap_and_last_admin_guard_do_not_depend_on_existing_test_admins(self):
  owner=self.user('homeowner')
  with self.app.app_context(),transaction() as c:
   save=c.begin_nested()
   try:
    query(c,"UPDATE profiles SET role='internal_engineering' WHERE role='internal_superadmin'")
    self.assertFalse(bootstrap(c,owner['id'])['applied']);self.assertEqual(one(c,'SELECT role FROM profiles WHERE id=:id',id=owner['id'])['role'],'homeowner')
    self.assertTrue(bootstrap(c,owner['id'],True)['applied'])
    with self.assertRaises(DomainError):bootstrap(c,owner['id'],True)
    with self.assertRaises(DomainError) as error:change_role(c,owner['id'],owner['id'],'internal_superadmin','homeowner','Cannot remove only administrator.')
    self.assertEqual(error.exception.code,'last_admin')
   finally:save.rollback()
 def test_current_only_manifest_is_not_commissioning_or_other_measurements(self):
  owner=self.user('homeowner');d=self.provision(owner)
  with self.app.app_context(),transaction() as c:query(c,"UPDATE devices SET install_state='provisioned',calibration_status='uncalibrated' WHERE id=:id",id=d['id'])
  channels={'current_a':{'unit':'A','has_calibration':False},'heartbeat':{'unit':'timestamp'}}
  manifest={'version':1,'schema_version':1,'calibration_version':'uncalibrated','channels':channels}
  for _ in range(2):
   r=self.client.post('/api/v1/device/events',json=self.envelope(d,'config',manifest=manifest));self.assertEqual(r.status_code,200,r.json)
  with self.app.app_context(),transaction() as c:
   state=one(c,'SELECT install_state,calibration_status FROM devices WHERE id=:id',id=d['id']);self.assertEqual(state['install_state'],'provisioned');self.assertEqual(state['calibration_status'],'uncalibrated');self.assertEqual(scalar(c,'SELECT count(*) FROM readings WHERE device_id=:id',id=d['id']),0)
  context=self.client.get('/api/v1/users/me/context',headers=self.headers(owner));device=next(x for x in context.json['devices'] if x['id']==d['id']);self.assertEqual(device['channel_manifest']['channels'],channels)
  altered={**manifest,'channels':{**channels,'voltage_v':{'unit':'V'}}}
  r=self.client.post('/api/v1/device/events',json=self.envelope(d,'config',manifest=altered));self.assertEqual(r.status_code,409)
 def test_signed_measurement_authorization_tracks_commissioning(self):
  from app.protocol import verify
  owner=self.user('homeowner');d=self.provision(owner)
  def permission():
   r=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll',max_commands=1,board='nodemcuv2',ota_supported=False));self.assertEqual(r.status_code,200,r.json)
   return verify(r.json['signed_time'],d['command_key'])['measurements_authorized']
  self.assertTrue(permission())
  with self.app.app_context(),transaction() as c:query(c,"UPDATE devices SET install_state='provisioned',calibration_status='uncalibrated' WHERE id=:id",id=d['id'])
  self.assertFalse(permission())
 def test_refresh_iat_cannot_replace_recent_actual_sign_in(self):
  now=int(time.time())
  def token(amr):return 'header.'+base64.urlsafe_b64encode(json.dumps({'iat':now,'amr':amr}).encode()).decode().rstrip('=')+'.signature'
  self.assertTrue(recent_auth(token([{'method':'password','timestamp':now}]),now))
  self.assertFalse(recent_auth(token([{'method':'password','timestamp':now-301}]),now));self.assertFalse(recent_auth(token([]),now));self.assertFalse(recent_auth('invalid',now))
 def test_low_memory_poll_is_bounded_and_prototype_never_receives_esp32_firmware(self):
  owner=self.user('homeowner');d=self.provision(owner)
  for limit in (0,17,True):self.assertEqual(self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll',max_commands=limit)).status_code,400)
  result=self.client.post('/api/v1/device/poll',json=self.envelope(d,'poll',max_commands=1,board='nodemcuv2',ota_supported=False));self.assertEqual(result.status_code,200,result.json);self.assertIsNone(result.json['firmware'])
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in StaffAccess.__dict__:setattr(StaffAccess,name,None)
del LiveIntegration
