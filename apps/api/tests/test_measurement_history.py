"""Real signed observations, stable pages and renewed row-scope checks."""
import urllib.parse
from datetime import datetime,timezone
from test_api import LiveIntegration
from app.db import transaction,query
class MeasurementHistory(LiveIntegration):
 def publish(self,d,at):
  response=self.client.post('/api/v1/device/events',json=self.envelope(d,occurred_at_ms=at,clock_quality='unknown' if at is None else 'trusted'))
  self.assertEqual(response.status_code,200,response.json)
 def test_paging_tied_times_filters_and_late_arrival_snapshot(self):
  user=self.user('homeowner');d=self.provision(user);at=int(datetime.now(timezone.utc).timestamp()*1000)-60000
  for time in [at,at,at-1000,at-2000,at-3000,None,None]:self.publish(d,time)
  self.drain();path='/api/v1/devices/'+d['id']+'/events';headers=self.headers(user)
  first=self.client.get(path+'?limit=2',headers=headers);self.assertEqual(first.status_code,200,first.json);all_items=first.json['items'];cursor=first.json['next_cursor'];self.assertTrue(cursor)
  self.publish(d,at-1500);self.drain() # Late arrival must not shift this traversal.
  while cursor:
   page=self.client.get(path+'?limit=2&cursor='+urllib.parse.quote(cursor),headers=headers)
   self.assertEqual(page.status_code,200,page.json);all_items+=page.json['items'];cursor=page.json['next_cursor']
  self.assertEqual(len(all_items),7);self.assertEqual(len({r['id'] for r in all_items}),7);self.assertEqual([r['occurred_at_ms'] for r in all_items[-2:]],[None,None])
  filtered=self.client.get(path+f'?from_ms={at-1000}&to_ms={at}',headers=headers)
  self.assertEqual([r['occurred_at_ms'] for r in filtered.json['items']],[at-1000])
  self.assertEqual(self.client.get(path+f'?from_ms={at-1000}&to_ms={at}&cursor='+first.json['next_cursor'],headers=headers).status_code,400)
  other=self.provision(user);self.assertEqual(self.client.get('/api/v1/devices/'+other['id']+'/events?cursor='+first.json['next_cursor'],headers=headers).status_code,400)
  for suffix in ['?cursor=garbage','?limit=0','?limit=101','?from_ms=1','?from_ms=2&to_ms=1','?limit=1&limit=2','?user_id=anything']:
   self.assertEqual(self.client.get(path+suffix,headers=headers).status_code,400,suffix)
 def test_revoked_viewer_cannot_continue_an_existing_cursor(self):
  owner=self.user('homeowner');viewer=self.user('homeowner');d=self.provision(owner);at=int(datetime.now(timezone.utc).timestamp()*1000)-60000
  # Grant floor predates these actual QA observations; no earlier resident is exposed.
  with self.app.app_context(),transaction() as c:
   query(c,"INSERT INTO device_viewers(device_id,viewer_user_id,added_by,created_at) VALUES(:d,:uid,:owner,now()-interval '1 day')",d=d['id'],uid=viewer['id'],owner=owner['id'])
  for i in range(3):self.publish(d,at-i*1000)
  self.drain();path='/api/v1/devices/'+d['id']+'/events';response=self.client.get(path+'?limit=1',headers=self.headers(viewer));self.assertEqual(response.status_code,200,response.json)
  with self.app.app_context(),transaction() as c:query(c,'UPDATE device_viewers SET revoked_at=now() WHERE device_id=:id',id=d['id'])
  self.assertEqual(self.client.get(path+'?cursor='+response.json['next_cursor'],headers=self.headers(viewer)).status_code,404)
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(MeasurementHistory,name,None)
del LiveIntegration
