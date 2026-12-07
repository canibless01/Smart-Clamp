from datetime import datetime,timezone,timedelta
from test_api import LiveIntegration
from app.db import transaction,one,query
from app.supply_history import usage_summary
class UsageComparison(LiveIntegration):
 def add_interval(self,d,start,end,energy,clock='trusted'):
  r=self.client.post('/api/v1/device/events',json=self.envelope(d,occurred_at_ms=end,clock_quality=clock,metrics={'import_mwh':energy}));self.assertEqual(r.status_code,200,r.json)
  with self.app.app_context(),transaction() as c:
   row=one(c,'SELECT id FROM readings WHERE device_id=:id AND occurred_at_ms=:at ORDER BY received_at DESC LIMIT 1',id=d['id'],at=end)
   query(c,"INSERT INTO usage_postings(reading_id,wallet_id,consumed_mwh,funded_mwh,interval_start_ms,accounting_quality) VALUES(:rid,:wid,:energy,0,:start,'measured')",rid=row['id'],wid=d['wallet']['id'],energy=energy,start=start)
 def test_equal_periods_are_exact_and_partial_coverage_does_not_claim_savings(self):
  owner=self.user('homeowner');other=self.user('homeowner');d=self.provision(owner);now=int(datetime.now(timezone.utc).timestamp()*1000);path='/api/v1/devices/'+d['id']+'/usage-comparison?days=1'
  r=self.client.get(path,headers=self.headers(owner));self.assertEqual(r.status_code,200,r.json);self.assertIsNone(r.json['current']['measured_mwh']);self.assertIsNone(r.json['difference_mwh'])
  self.add_interval(d,now-60000,now-30000,1234567);self.add_interval(d,now-86400000-60000,now-86400000-30000,2345678)
  r=self.client.get(path,headers=self.headers(owner));self.assertEqual(r.json['current']['measured_mwh'],1234567);self.assertEqual(r.json['previous']['measured_mwh'],2345678);self.assertEqual(r.json['current']['covered_ms'],30000);self.assertIsNone(r.json['difference_mwh']);self.assertFalse(r.json['complete_comparison'])
  self.assertEqual(self.client.get(path,headers=self.headers(other)).status_code,404)
  grant=self.client.post('/api/v1/devices/'+d['id']+'/viewers',headers=self.headers(owner),json={'viewer_phone':other['phone'],'expires_in_hours':1});self.assertEqual(grant.status_code,201,grant.json)
  private=self.client.get(path,headers=self.headers(other));self.assertEqual(private.status_code,200,private.json);self.assertIsNone(private.json['current']['measured_mwh'])
  self.assertEqual(self.client.delete('/api/v1/devices/'+d['id']+'/viewers/'+grant.json['id'],headers=self.headers(owner)).status_code,200)
  self.assertEqual(self.client.get(path,headers=self.headers(other)).status_code,404)
  for suffix in ('?days=365','?days=bad','?days=1&unsupported=1','?days=1&days=30'):self.assertEqual(self.client.get(path.split('?')[0]+suffix,headers=self.headers(owner)).status_code,400)
 def test_boundaries_zero_unknown_overlap_and_private_floor(self):
  owner=self.user('homeowner');d=self.provision(owner);end=datetime.now(timezone.utc)-timedelta(seconds=1);start=end-timedelta(seconds=60);a=int(start.timestamp()*1000);b=int(end.timestamp()*1000)
  self.add_interval(d,a,b,0)
  with self.app.app_context(),transaction() as c:
   result=usage_summary(c,d,start,end,None);self.assertEqual(result['measured_mwh'],0);self.assertEqual(result['coverage'],1);self.assertEqual(result['unknown_ms'],0)
   private=usage_summary(c,d,start,end,start+timedelta(seconds=1));self.assertIsNone(private['measured_mwh']);self.assertEqual(private['coverage'],0)
   clipped=usage_summary(c,d,start+timedelta(seconds=1),end,None);self.assertIsNone(clipped['measured_mwh'])
  self.add_interval(d,a+1000,b-1000,42)
  with self.app.app_context(),transaction() as c:
   result=usage_summary(c,d,start,end,None);self.assertTrue(result['overlapping_intervals']);self.assertIsNone(result['measured_mwh']);self.assertIsNone(result['coverage'])
 def test_untrusted_intervals_are_not_measured_coverage(self):
  owner=self.user('homeowner');d=self.provision(owner);end=datetime.now(timezone.utc)-timedelta(seconds=1);start=end-timedelta(seconds=60)
  self.add_interval(d,int(start.timestamp()*1000),int(end.timestamp()*1000),1000,'estimated')
  with self.app.app_context(),transaction() as c:
   result=usage_summary(c,d,start,end,None);self.assertEqual(result['intervals'],0);self.assertIsNone(result['measured_mwh'])
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in UsageComparison.__dict__:setattr(UsageComparison,name,None)
del LiveIntegration

class CalendarAndCreditIntegration(UsageComparison):
 def test_calendar_and_credit_scopes(self):
  owner=self.user('homeowner');other=self.user('homeowner');d=self.provision(owner);base='/api/v1/devices/'+d['id']
  for path in ('/history-summary','/credit-estimate'):
   self.assertEqual(self.client.get(base+path,headers=self.headers(other)).status_code,404)
   self.assertEqual(self.client.get(base+path+'?unexpected=1',headers=self.headers(owner)).status_code,400)
  history=self.client.get(base+'/history-summary',headers=self.headers(owner));self.assertEqual(history.status_code,200,history.json);self.assertEqual(len(history.json['daily']),7);self.assertEqual(len(history.json['monthly']),6);self.assertIsNone(history.json['observed_peak'])
  credit=self.client.get(base+'/credit-estimate',headers=self.headers(owner));self.assertEqual(credit.status_code,200,credit.json);self.assertEqual(credit.json['reason'],'policy_unconfigured');self.assertIsNone(credit.json['days_remaining'])
  grant=self.client.post(base+'/viewers',headers=self.headers(owner),json={'viewer_phone':other['phone'],'expires_in_hours':1});self.assertEqual(grant.status_code,201,grant.json)
  self.assertEqual(self.client.get(base+'/history-summary',headers=self.headers(other)).status_code,200)
  self.assertEqual(self.client.get(base+'/credit-estimate',headers=self.headers(other)).status_code,404)
  self.assertEqual(self.client.delete(base+'/viewers/'+grant.json['id'],headers=self.headers(owner)).status_code,200)
  self.assertEqual(self.client.get(base+'/history-summary',headers=self.headers(other)).status_code,404)
for name in dir(UsageComparison):
 if name.startswith('test_') and name not in CalendarAndCreditIntegration.__dict__:setattr(CalendarAndCreditIntegration,name,None)
