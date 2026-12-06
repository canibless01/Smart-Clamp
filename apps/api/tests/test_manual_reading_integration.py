"""Real Auth/schema acceptance, run only against the configured isolated QA stack."""
import uuid
from test_api import LiveIntegration
from app.db import transaction,one,query
class ManualReadingIntegration(LiveIntegration):pass
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(ManualReadingIntegration,name,None)
del LiveIntegration

def test_owner_idempotency_and_reader_guard(self):
 owner=self.user('homeowner');other=self.user('homeowner');meter=str(uuid.uuid4())
 with self.app.app_context(),transaction() as c:
  query(c,"INSERT INTO linked_meters(id,owner_id,meter_number,disco_name) VALUES(:id,:uid,:num,'qa')",id=meter,uid=owner['id'],num=uuid.uuid4().hex)
 path='/api/v1/meters/'+meter+'/manual-reading';key=str(uuid.uuid4());entry={'reading_kwh':'12.000001','recorded_at':'2025-01-01T00:00:00Z'}
 first=self.client.post(path,headers=self.headers(owner,key),json=entry);self.assertEqual(first.status_code,201,first.json)
 again=self.client.post(path,headers=self.headers(owner,key),json=entry);self.assertEqual(again.status_code,201);self.assertEqual(again.json['id'],first.json['id'])
 self.assertEqual(self.client.get(path,headers=self.headers(other)).status_code,404)
 self.assertEqual(self.client.post(path,headers=self.headers(other),json=entry).status_code,404)
 result=self.client.get(path,headers=self.headers(owner));self.assertEqual(result.json['items'][0]['source'],'manual');self.assertEqual(result.json['items'][0]['reading_kwh'],'12.000001')
 with self.app.app_context(),transaction() as c:
  self.assertEqual(one(c,'SELECT count(*) AS n FROM manual_readings WHERE linked_meter_id=:id',id=meter)['n'],1)
  query(c,"INSERT INTO devices(id,profile,owner_id,linked_meter_id) VALUES(:id,'ir_reader',:uid,:meter)",id=str(uuid.uuid4()),uid=owner['id'],meter=meter)
 self.assertFalse(self.client.get(path,headers=self.headers(owner)).json['manual_entry_available'])
 self.assertEqual(self.client.post(path,headers=self.headers(owner),json=entry).status_code,409)
ManualReadingIntegration.test_owner_idempotency_and_reader_guard=test_owner_idempotency_and_reader_guard
