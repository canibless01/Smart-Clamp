from test_api import LiveIntegration
from app.db import transaction,one,query,scalar,audit
class ViewerAudit(LiveIntegration):
 def grant(self):
  owner=self.user('homeowner');guest=self.user('homeowner');d=self.provision(owner)
  r=self.client.post('/api/v1/devices/'+d['id']+'/viewers',json={'viewer_phone':guest['phone'],'expires_in_hours':1},headers=self.headers(owner));self.assertEqual(r.status_code,201,r.json)
  return owner,guest,d,r.json['id']
 def test_viewer_reads_are_recorded_once_without_request_secrets(self):
  owner,guest,d,grant=self.grant();base='/api/v1/devices/'+d['id']
  for path in (base+'/events?limit=1',base+'/usage-comparison?days=1','/api/v1/users/me/context'):
   r=self.client.get(path,headers=self.headers(guest));self.assertEqual(r.status_code,200,r.json)
  r=self.client.get(base+'/viewer-access',headers=self.headers(owner));self.assertEqual(r.status_code,200,r.json);self.assertEqual(len(r.json['items']),3);self.assertNotIn(guest['phone'],r.get_data(as_text=True));self.assertFalse(any('?' in row['route'] for row in r.json['items']))
  with self.app.app_context(),transaction() as c:self.assertEqual(scalar(c,"SELECT count(*) FROM audit_log WHERE action='viewer_device_read' AND target_id=:id AND actor_id=:uid",id=d['id'],uid=guest['id']),3)
  self.assertEqual(self.client.get(base+'/viewer-access',headers=self.headers(guest)).status_code,404)
  other=self.user('homeowner');self.assertEqual(self.client.get(base+'/viewer-access',headers=self.headers(other)).status_code,404)
  self.assertEqual(self.client.delete(base+'/viewers/'+grant,headers=self.headers(owner)).status_code,200)
  self.assertEqual(self.client.get(base+'/events',headers=self.headers(guest)).status_code,404)
 def test_access_history_is_paged_and_hides_grants_issued_by_other_residents(self):
  owner,guest,d,grant=self.grant();base='/api/v1/devices/'+d['id']+'/viewer-access'
  with self.app.app_context(),transaction() as c:
   for index in range(53):audit(c,guest['id'],'viewer_device_read',d['id'],{'grant_id':grant,'grant_owner_id':owner['id'],'route':'/api/v1/devices/<device_id>/events','method':'GET'})
   audit(c,guest['id'],'viewer_device_read',d['id'],{'grant_id':grant,'grant_owner_id':guest['id'],'route':'private-other-grant','method':'GET'})
  first=self.client.get(base,headers=self.headers(owner));self.assertEqual(len(first.json['items']),50);self.assertIsNotNone(first.json['next_cursor']);self.assertNotIn('private-other-grant',first.get_data(as_text=True))
  second=self.client.get(base+'?before_id='+first.json['next_cursor'],headers=self.headers(owner));self.assertEqual(len(second.json['items']),3);self.assertIsNone(second.json['next_cursor']);self.assertTrue(set(x['id'] for x in first.json['items']).isdisjoint(x['id'] for x in second.json['items']))
  for suffix in ('?before_id=0','?before_id=-1','?before_id=99999999999999999999','?before_id=1&before_id=2','?other=1'):self.assertEqual(self.client.get(base+suffix,headers=self.headers(owner)).status_code,400)
for name in dir(LiveIntegration):
 if name.startswith('test_') and name not in ViewerAudit.__dict__:setattr(ViewerAudit,name,None)
del LiveIntegration
