"""Monthly reports: actual PostgreSQL, signed QA telemetry and immutable signatures."""
import pathlib,tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from test_api import LiveIntegration
from app.db import transaction,one,query,scalar
from app.report_schedule import next_month,process_due,LAGOS
class ReportSchedule(LiveIntegration):
 def setUp(self):
  super().setUp();self.tmp=tempfile.TemporaryDirectory(prefix='smartclamp-monthly-report-');self.signkeyfile=pathlib.Path(self.tmp.name)/'signer.pem'
  private=rsa.generate_private_key(public_exponent=65537,key_size=3072);self.signkeyfile.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));self.signkeyfile.chmod(0o600)
  self.previous=self.app.config.get('REPORT_SIGNING_KEY_FILE');self.app.config['REPORT_SIGNING_KEY_FILE']=str(self.signkeyfile)
 def tearDown(self):
  if self.previous:self.app.config['REPORT_SIGNING_KEY_FILE']=self.previous
  else:self.app.config.pop('REPORT_SIGNING_KEY_FILE',None)
  self.tmp.cleanup()
 def setup_due(self,telemetry=True):
  user=self.user('homeowner');dev=self.provision(user);path='/api/v1/devices/'+dev['id']+'/report-schedule';created=self.client.post(path,headers=self.headers(user),json={'enabled':True,'expected_version':0});self.assertEqual(created.status_code,200,created.json)
  now=datetime.now(LAGOS);end=datetime(now.year,now.month,1,tzinfo=LAGOS).astimezone(timezone.utc);start=datetime(now.year-(now.month==1),12 if now.month==1 else now.month-1,1,tzinfo=LAGOS).astimezone(timezone.utc)
  if telemetry:
   for i in range(3):
    event=self.envelope(dev,occurred_at_ms=int(start.timestamp()*1000)+(i+1)*60000,metrics={'voltage_mv':230000,'import_mwh':i*1000000})
    response=self.client.post('/api/v1/device/events',json=event);self.assertEqual(response.status_code,200,response.json);self.drain()
  # QA fixture represents a prior recorded opt-in; production API never accepts backdated periods.
  with self.app.app_context(),transaction() as c:query(c,"UPDATE device_report_schedules SET enabled_since=:start-interval '1 day',period_start=:start,next_check_at=:end WHERE device_id=:id",id=dev['id'],start=start,end=end)
  return user,dev,path,start,end
 def test_schedule_requires_scope_version_and_starts_at_explicit_opt_in(self):
  owner=self.user('homeowner');dev=self.provision(owner);path='/api/v1/devices/'+dev['id']+'/report-schedule'
  before=datetime.now(timezone.utc);response=self.client.post(path,headers=self.headers(owner),json={'enabled':True,'expected_version':0});self.assertEqual(response.status_code,200,response.json)
  first=datetime.fromisoformat(response.json['schedule']['period_start']);self.assertTrue(before<=first<=datetime.now(timezone.utc));self.assertEqual(datetime.fromisoformat(response.json['schedule']['next_period_end']),next_month(first))
  self.assertEqual(self.client.post(path,headers=self.headers(owner),json={'enabled':False,'expected_version':0}).status_code,409)
  self.assertEqual(self.client.get(path,headers=self.headers(self.user())).status_code,404)
  self.assertEqual(self.client.post(path,headers=self.headers(owner),json={'enabled':True,'expected_version':1,'period_start':'2020-01-01'}).status_code,400)
  with self.app.app_context():self.assertEqual(process_due(),0)
 def test_concurrent_workers_issue_once_private_signature_summary_and_csv(self):
  owner,dev,path,start,end=self.setup_due()
  def run(_):
   with self.app.app_context():return process_due()
  with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(sum(pool.map(run,range(2))),1)
  state=self.client.get(path,headers=self.headers(owner)).json['schedule'];self.assertIsNotNone(state['last_completed_at']);rid=state['last_report_id']
  report=self.client.get('/api/v1/reports/'+rid,headers=self.headers(owner));self.assertEqual(report.status_code,200,report.json);self.assertTrue(report.json['signature_valid']);self.assertTrue(report.json['revoked'])
  snap=report.json['snapshot'];self.assertEqual(snap['environment'],'isolated_qa');self.assertEqual(snap['measured_consumption_mwh'],2000000);self.assertEqual(snap['coverage']['eligible_intervals'],2);self.assertEqual(snap['coverage']['observation_count'],3);self.assertEqual(snap['readings'],[])
  with self.app.app_context(),transaction() as c:
   self.assertEqual(scalar(c,'SELECT count(*) FROM scheduled_report_issues WHERE device_id=:id',id=dev['id']),1)
   self.assertEqual(scalar(c,"SELECT count(*) FROM notifications WHERE recipient_id=:uid AND template_key='report.monthly_ready' AND channel='in_app'",uid=owner['id']),1)
  exported=self.client.post('/api/v1/reports/'+rid+'/exports',headers=self.headers(owner),json={});self.assertEqual(exported.status_code,201,exported.json)
  csv=self.client.get('/api/v1'+exported.json['download_path'],headers=self.headers(owner));self.assertIn('measured_consumption_mwh',csv.text);self.assertEqual(len(csv.text.splitlines()),2)
  self.assertEqual(self.client.get('/api/v1/reports/'+rid,headers=self.headers(self.user())).status_code,404)
 def test_missing_signer_retries_without_skipping_and_empty_sources_stay_unknown(self):
  owner,dev,path,start,end=self.setup_due(telemetry=False);self.app.config['REPORT_SIGNING_KEY_FILE']=''
  with self.app.app_context():self.assertEqual(process_due(),0)
  state=self.client.get(path,headers=self.headers(owner)).json['schedule'];self.assertEqual(state['last_error'],'report_signing_unavailable');self.assertIsNone(state['last_report_id']);self.assertEqual(datetime.fromisoformat(state['period_start']),start)
  self.app.config['REPORT_SIGNING_KEY_FILE']=str(self.signkeyfile)
  with self.app.app_context(),transaction() as c:query(c,'UPDATE device_report_schedules SET next_check_at=now() WHERE device_id=:id',id=dev['id'])
  with self.app.app_context():self.assertEqual(process_due(),1)
  rid=self.client.get(path,headers=self.headers(owner)).json['schedule']['last_report_id'];snap=self.client.get('/api/v1/reports/'+rid,headers=self.headers(owner)).json['snapshot'];self.assertIsNone(snap['measured_consumption_mwh']);self.assertEqual(snap['consumption_status'],'unavailable')
  dates={'device_id':dev['id'],'period_start':start.astimezone(LAGOS).strftime('%Y-%m-%d'),'period_end':end.astimezone(LAGOS).strftime('%Y-%m-%d')}
  created=self.client.post('/api/v1/reports',headers=self.headers(owner),json=dates);self.assertEqual(created.status_code,201,created.json)
  manual=self.client.get('/api/v1/reports/'+created.json['id'],headers=self.headers(owner)).json['snapshot'];self.assertIsNone(manual['measured_consumption_mwh']);self.assertEqual(manual['consumption_status'],'unavailable')
 def test_overlapping_intervals_make_manual_and_scheduled_aggregates_unknown(self):
  owner,dev,path,start,end=self.setup_due(telemetry=False);base=int(start.timestamp()*1000)
  for offset,begin,energy,clock in [(60000,0,100,'trusted'),(120000,30000,200,'trusted'),(180000,120000,300,'estimated')]:
   response=self.client.post('/api/v1/device/events',json=self.envelope(dev,occurred_at_ms=base+offset,clock_quality=clock,metrics={'import_mwh':energy}));self.assertEqual(response.status_code,200,response.json)
   with self.app.app_context(),transaction() as c:
    reading=one(c,'SELECT id FROM readings WHERE device_id=:id AND occurred_at_ms=:at',id=dev['id'],at=base+offset)
    query(c,"INSERT INTO usage_postings(reading_id,wallet_id,consumed_mwh,funded_mwh,interval_start_ms,accounting_quality) VALUES(:reading,:wallet,:energy,0,:start,'measured')",reading=reading['id'],wallet=dev['wallet']['id'],energy=energy,start=base+begin)
  dates={'device_id':dev['id'],'period_start':start.astimezone(LAGOS).strftime('%Y-%m-%d'),'period_end':end.astimezone(LAGOS).strftime('%Y-%m-%d')}
  created=self.client.post('/api/v1/reports',headers=self.headers(owner),json=dates);self.assertEqual(created.status_code,201,created.json)
  with self.app.app_context():self.assertEqual(process_due(),1)
  scheduled=self.client.get(path,headers=self.headers(owner)).json['schedule']['last_report_id']
  for rid in (created.json['id'],scheduled):
   response=self.client.get('/api/v1/reports/'+rid,headers=self.headers(owner));self.assertEqual(response.status_code,200,response.json)
   snap=response.json['snapshot'];self.assertEqual(snap['consumption_status'],'overlapping_intervals');self.assertIsNone(snap['measured_consumption_mwh']);self.assertIsNone(snap['coverage']['counter_interval_ms']);self.assertEqual(snap['coverage']['eligible_intervals'],2)
 def test_manual_report_refuses_former_tenant_period_after_handover(self):
  owner,dev,path,start,end=self.setup_due(telemetry=False);tenant=self.user()
  with self.app.app_context(),transaction() as c:
   building=one(c,"INSERT INTO buildings(landlord_id,name,address,meter_type) VALUES(:uid,'QA report scope','QA','with_meter') RETURNING id",uid=owner['id'])['id']
   room=one(c,"INSERT INTO rooms(building_id,label) VALUES(:building,'QA report room') RETURNING id",building=building)['id']
   query(c,'UPDATE devices SET room_id=:room,building_id=:building WHERE id=:device',room=room,building=building,device=dev['id'])
   query(c,'INSERT INTO occupancies(room_id,tenant_id,start_at,end_at) VALUES(:room,:tenant,:start,:end)',room=room,tenant=tenant['id'],start=start+timedelta(days=1),end=start+timedelta(days=3))
  def dates(a,b):return {'device_id':dev['id'],'period_start':a.astimezone(LAGOS).strftime('%Y-%m-%d'),'period_end':b.astimezone(LAGOS).strftime('%Y-%m-%d')}
  denied=self.client.post('/api/v1/reports',headers=self.headers(owner),json=dates(start,end));self.assertEqual(denied.status_code,403,denied.json);self.assertEqual(denied.json['code'],'report_resident_scope')
  safe=self.client.post('/api/v1/reports',headers=self.headers(owner),json=dates(start-timedelta(days=2),start));self.assertEqual(safe.status_code,201,safe.json)
 def test_scope_change_pauses_and_new_owner_cannot_receive_previous_report_reference(self):
  owner,dev,path,start,end=self.setup_due(telemetry=False)
  with self.app.app_context():self.assertEqual(process_due(),1)
  other=self.user('homeowner')
  with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET owner_id=:uid WHERE id=:id',id=dev['id'],uid=other['id'])
  self.assertEqual(self.client.get(path,headers=self.headers(owner)).status_code,404)
  state=self.client.get(path,headers=self.headers(other)).json['schedule'];self.assertFalse(state['enabled']);self.assertIsNone(state['last_report_id'])
  state=self.client.post(path,headers=self.headers(other),json={'enabled':False,'expected_version':state['version']}).json['schedule'];self.assertIsNone(state['last_report_id'])
 def test_resident_handover_pauses_schedule_and_legacy_disable_is_not_fake_enable(self):
  owner=self.user('landlord');dev=self.provision(owner)
  building=self.client.post('/api/v1/buildings',headers=self.headers(owner),json={'name':'QA scheduled residence','address':'QA only','meter_type':'with_meter'}).json['building_id']
  room=self.client.post('/api/v1/buildings/'+building+'/rooms',headers=self.headers(owner),json={'label':'QA room'}).json['room_id']
  with self.app.app_context(),transaction() as c:query(c,'UPDATE devices SET building_id=:b,room_id=:r WHERE id=:d',b=building,r=room,d=dev['id'])
  path='/api/v1/devices/'+dev['id']+'/report-schedule';self.assertEqual(self.client.post(path,headers=self.headers(owner),json={'enabled':True,'expected_version':0}).status_code,200)
  invite=self.client.post('/api/v1/rooms/'+room+'/invitations',headers=self.headers(owner),json={}).json['invite_link'].split('token=')[1]
  tenant=self.user();joined=self.client.post('/api/v1/invitations/accept',headers=self.headers(tenant),json={'token':invite});self.assertEqual(joined.status_code,200,joined.json)
  with self.app.app_context(),transaction() as c:
   row=one(c,'SELECT * FROM device_report_schedules WHERE device_id=:id',id=dev['id']);self.assertFalse(row['enabled']);self.assertEqual(row['last_error'],'scope_changed')
  self.assertEqual(self.client.get(path,headers=self.headers(owner)).status_code,404)
  version=self.client.get(path,headers=self.headers(tenant)).json['schedule']['version'];self.assertEqual(self.client.post(path,headers=self.headers(tenant),json={'enabled':True,'expected_version':version}).status_code,200)
  self.assertEqual(self.client.patch('/api/v1/users/me/report-preferences',headers=self.headers(tenant),json={'auto_delivery_enabled':True}).status_code,422)
  self.assertEqual(self.client.patch('/api/v1/users/me/report-preferences',headers=self.headers(tenant),json={'auto_delivery_enabled':False}).status_code,200)
  self.assertFalse(self.client.get(path,headers=self.headers(tenant)).json['schedule']['enabled'])
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(ReportSchedule,name,None)
del LiveIntegration
