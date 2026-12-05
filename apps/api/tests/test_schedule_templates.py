from test_api import LiveIntegration
from app.db import transaction,scalar
from app.business_rules import validate
from app.db import DomainError
class ScheduleTemplates(LiveIntegration):
 def test_templates_are_scoped_versioned_and_do_not_apply_a_policy(self):
  admin=self.promote(self.user('homeowner'),'internal_superadmin');owner=self.user('homeowner');other=self.user('homeowner');d=self.provision(owner);unrelated=self.provision(other)
  template={'id':'late_monday','name':'Monday evening','description':'A reviewed starting point, not confirmed supply.','windows':[{'start':1080,'end':1440}]}
  path='/api/v1/ops/settings/automation.schedule_templates';body={'value':[template],'expected_version':0,'reason':'Reviewed isolated QA weekly starting point.','scope_type':'device','scope_ref':d['id']}
  self.assertEqual(self.client.post(path,headers=self.headers(owner),json=body).status_code,403)
  r=self.client.post(path,headers=self.headers(admin),json=body);self.assertEqual(r.status_code,201,r.json)
  settings=self.client.get('/api/v1/devices/'+d['id']+'/automation',headers=self.headers(owner));self.assertEqual(settings.status_code,200,settings.json);self.assertEqual(settings.json['schedule_templates'],[template]);self.assertEqual(settings.json['schedule_template_source']['version'],1);self.assertEqual(settings.json['status'],'not_configured');self.assertFalse(settings.json['can_configure']);self.assertFalse(settings.json['physical_switching_confirmed'])
  other_settings=self.client.get('/api/v1/devices/'+unrelated['id']+'/automation',headers=self.headers(other));self.assertEqual(other_settings.json['schedule_templates'],[])
  self.assertEqual(self.client.get('/api/v1/devices/'+d['id']+'/automation',headers=self.headers(other)).status_code,404)
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM device_automation_policies WHERE device_id=:id',id=d['id']),0)
  self.assertEqual(self.client.post(path,headers=self.headers(admin),json=body).status_code,409)
 def test_invalid_optional_catalogue_does_not_hide_current_settings(self):
  from unittest.mock import patch
  owner=self.user('homeowner');d=self.provision(owner)
  with patch.dict(self.app.config,{'AUTOMATION_SCHEDULE_TEMPLATES_JSON':'not json'}):
   result=self.client.get('/api/v1/devices/'+d['id']+'/automation',headers=self.headers(owner));self.assertEqual(result.status_code,200,result.json);self.assertIsNone(result.json['schedule_templates']);self.assertIsNotNone(result.json['schedule_template_warning']);self.assertEqual(result.json['status'],'not_configured');self.assertFalse(result.json['physical_switching_confirmed'])
 def test_catalogue_rejects_ambiguous_or_invalid_windows(self):
  template={'id':'weekly','name':'Weekly schedule','description':'','windows':[{'start':0,'end':10080}]}
  self.assertEqual(validate('automation.schedule_templates',[template]),[template]);self.assertEqual(validate('automation.schedule_templates',[]),[])
  invalid=[[template,template],[{**template,'id':'not a slug'}],[{**template,'name':' '}],[{**template,'windows':[]}],[{**template,'windows':[{'start':True,'end':60}]}],[{**template,'windows':[{'start':50,'end':100},{'start':0,'end':60}]}],[{**template,'windows':[{'start':0,'end':10081}]}],[{**template,'windows':[{'start':0,'end':60,'unexpected':1}]}]]
  for value in invalid:
   with self.subTest(value=value),self.assertRaises(DomainError):validate('automation.schedule_templates',value)
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in ScheduleTemplates.__dict__:setattr(ScheduleTemplates,name,None)
del LiveIntegration
