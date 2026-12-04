from test_api import LiveIntegration
from app.db import transaction,query,one,scalar
class InstallationStatus(LiveIntegration):
 def setup_job(self):
  ops=self.promote(self.user('homeowner'),'internal_ops');tech=self.promote(self.user('homeowner'),'installer');owner=self.user('homeowner');device=self.provision(owner)
  result=self.client.post('/api/v1/ops/jobs',json={'device_id':device['id'],'kind':'installation'},headers=self.headers(ops))
  self.assertEqual(result.status_code,201,result.json);path='/api/v1/jobs/'+result.json['id']
  with self.app.app_context(),transaction() as c:query(c,"UPDATE jobs SET assignee_id=:uid,status='assigned' WHERE id=:id",uid=tech['id'],id=result.json['id'])
  return ops,tech,owner,device,path
 def test_diagnostics_are_scoped_allowlisted_and_not_commissioning(self):
  ops,tech,owner,d,path=self.setup_job();other=self.promote(self.user('homeowner'),'installer')
  for u in (owner,other):self.assertEqual(self.client.get(path,headers=self.headers(u)).status_code,404)
  diagnostics={'adc_input_verified':True,'calibrated':False,'waveform_valid':True,'adc_rms_millicounts':72250,'contact_feedback':False,'measurements_authorized':False,'wifi_password':'must-never-leak','customer_email':'private@example.test'}
  result=self.client.post('/api/v1/device/events',json=self.envelope(d,'heartbeat',diagnostics=diagnostics));self.assertEqual(result.status_code,200,result.json)
  for u in (ops,tech):
   r=self.client.get(path,headers=self.headers(u));self.assertEqual(r.status_code,200,r.json);evidence=r.json['diagnostics'];self.assertTrue(evidence['recent']);self.assertEqual(evidence['reported']['adc_rms_counts'],72.25);self.assertIs(evidence['reported']['calibrated'],False);self.assertNotIn('must-never-leak',r.get_data(as_text=True));self.assertNotIn('private@example.test',r.get_data(as_text=True));self.assertFalse(r.json['commissioning_available'])
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,'SELECT count(*) FROM readings WHERE device_id=:id',id=d['id']),0)
 def test_missing_and_malformed_diagnostics_are_unknown_not_zero(self):
  _,tech,_,d,path=self.setup_job()
  r=self.client.get(path,headers=self.headers(tech));self.assertIsNone(r.json['diagnostics']['received_at']);self.assertFalse(r.json['diagnostics']['recent']);self.assertTrue(all(x is None for x in r.json['diagnostics']['reported'].values()))
  for diagnostics in ({'calibrated':'yes','adc_input_verified':1,'adc_rms_millicounts':True},['unsupported'],{'adc_rms_millicounts':1024000}):
   r=self.client.post('/api/v1/device/events',json=self.envelope(d,'heartbeat',diagnostics=diagnostics));self.assertEqual(r.status_code,200,r.json)
   r=self.client.get(path,headers=self.headers(tech));self.assertTrue(all(x is None for x in r.json['diagnostics']['reported'].values()))
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in InstallationStatus.__dict__:setattr(InstallationStatus,name,None)
del LiveIntegration
