from concurrent.futures import ThreadPoolExecutor
from test_api import LiveIntegration
from app.db import transaction,one,scalar,DomainError
from app.appliance_model import guidance_rules
class Appliances(LiveIntegration):
 def appliance(self,**extra):return {'name':'Desk fan','category':'fan','rated_power_mw':None,'voltage_sensitive':None,'notes':'User-entered note','device_id':None,**extra}
 def current(self,user):
  r=self.client.get('/api/v1/users/me/appliances',headers=self.headers(user));self.assertEqual(r.status_code,200,r.json);return r.json
 def test_private_manual_crud_preserves_other_preferences_and_unknowns(self):
  owner=self.user('homeowner');other=self.user('homeowner');start=self.current(owner);base='/api/v1/users/me/appliances'
  self.assertEqual(self.client.get(base).status_code,401)
  r=self.client.post(base,json={'expected_version':start['version'],'appliance':self.appliance()},headers=self.headers(owner));self.assertEqual(r.status_code,201,r.json);item=r.json['item'];self.assertEqual(item['source'],'user_entered');self.assertIsNone(item['rated_power_mw']);self.assertIsNone(item['voltage_sensitive'])
  self.assertEqual(self.current(other)['items'],[])
  self.assertEqual(self.client.put(base+'/'+item['id'],json={'expected_version':self.current(other)['version'],'appliance':self.appliance(name='Cannot alter another account')},headers=self.headers(other)).status_code,404)
  self.assertEqual(self.client.post(base,json={'expected_version':start['version'],'appliance':self.appliance(name='Stale copy')},headers=self.headers(owner)).status_code,409)
  prefs=self.client.patch('/api/v1/users/me/preferences',json={'email_enabled':False},headers=self.headers(owner));self.assertEqual(prefs.status_code,200,prefs.json)
  fresh=self.current(owner);r=self.client.put(base+'/'+item['id'],json={'expected_version':fresh['version'],'appliance':self.appliance(rated_power_mw=45000,voltage_sensitive=True)},headers=self.headers(owner));self.assertEqual(r.status_code,200,r.json);self.assertEqual(r.json['item']['created_at'],item['created_at'])
  with self.app.app_context(),transaction() as c:
   stored=one(c,'SELECT value FROM user_preferences WHERE user_id=:id',id=owner['id'])['value'];self.assertIs(stored['email_enabled'],False)
   logs=str(one(c,"SELECT metadata FROM audit_log WHERE actor_id=:id AND action='appliance_added'",id=owner['id'])['metadata']);self.assertNotIn('Desk fan',logs);self.assertNotIn('User-entered note',logs)
  r=self.client.delete(base+'/'+item['id'],json={'expected_version':r.json['version']},headers=self.headers(owner));self.assertEqual(r.status_code,200,r.json);self.assertEqual(self.current(owner)['items'],[])
 def test_association_requires_current_device_authority_and_input_is_typed(self):
  owner=self.user('homeowner');other=self.user('homeowner');d=self.provision(owner);base='/api/v1/users/me/appliances';version=self.current(other)['version']
  r=self.client.post(base,json={'expected_version':version,'appliance':self.appliance(device_id=d['id'])},headers=self.headers(other));self.assertEqual(r.status_code,404)
  for fields in ({'rated_power_mw':0},{'rated_power_mw':True},{'rated_power_mw':1.5},{'voltage_sensitive':'yes'},{'category':'inferred_from_sensor'},{'name':' '},{'notes':'x'*1001}):
   r=self.client.post(base,json={'expected_version':version,'appliance':self.appliance(**fields)},headers=self.headers(other));self.assertEqual(r.status_code,400,r.json)
  self.assertFalse(self.current(owner)['measured_attribution_available']);self.assertEqual([v['id'] for v in self.current(owner)['eligible_devices']],[d['id']])
 def test_concurrent_edits_do_not_overwrite_each_other(self):
  owner=self.user('homeowner');version=self.current(owner)['version']
  def create(name):
   with self.app.test_client() as client:return client.post('/api/v1/users/me/appliances',headers=self.headers(owner),json={'expected_version':version,'appliance':self.appliance(name=name)}).status_code
  with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(create,['First draft','Second draft']))
  self.assertEqual(sorted(codes),[201,409]);self.assertEqual(len(self.current(owner)['items']),1)
 def test_guidance_is_configured_and_no_checklist_qualifies_hardware(self):
  owner=self.user('homeowner');admin=self.promote(self.user('homeowner'),'internal_superadmin');self.assertEqual(self.current(owner)['guidance'],[])
  rule={'id':'manufacturer_check','event_type':'over_voltage','category':'all','title':'Review appliance instructions','steps':['Check the manufacturer documentation for the listed appliance.'],'source_url':'https://example.com/manual'}
  info=self.client.get('/api/v1/ops/settings/appliances.guidance_rules?scope_type=global',headers=self.headers(admin)).json;version=info['latest_version'];previous=info['resolved']['configured_value']
  r=self.client.post('/api/v1/ops/settings/appliances.guidance_rules',json={'scope_type':'global','expected_version':version,'value':[rule],'reason':'Approved isolated QA guidance example.'},headers=self.headers(admin));self.assertEqual(r.status_code,201,r.json)
  data=self.current(owner);self.assertEqual(data['guidance'],[rule]);self.assertFalse(data['measured_attribution_available']);self.assertEqual(data['items'],[])
  # Clear only the global QA catalogue so later classes see the default-empty behavior.
  self.assertEqual(self.client.post('/api/v1/ops/settings/appliances.guidance_rules',json={'scope_type':'global','expected_version':version+1,'value':previous,'reason':'End isolated guidance fixture.'},headers=self.headers(admin)).status_code,201)
  for field in ({'source_url':'javascript:alert(1)'},{'source_url':'https://user:secret@example.com/manual'},{'steps':[]},{'event_type':'inferred_theft'},{'category':'unknown_sensor_model'}):
   with self.assertRaises(DomainError):guidance_rules([{**rule,**field}])
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in Appliances.__dict__:setattr(Appliances,name,None)
del LiveIntegration
