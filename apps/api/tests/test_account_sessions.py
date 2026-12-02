"""Real GoTrue revocation, current-session preservation and own-row inventory."""
import base64,json
from test_api import LiveIntegration
class SessionIntegration(LiveIntegration):pass
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(SessionIntegration,name,None)
del LiveIntegration

def test_own_inventory_and_revoking_others_keeps_current_refresh(self):
 user=self.user('homeowner');other=self.user('homeowner');first=self.client.post('/api/v1/auth/login',json={'phone':user['phone'],'password':user['password']},headers={'User-Agent':'QA first browser'})
 self.assertEqual(first.status_code,200,first.json)
 second=self.client.post('/api/v1/auth/login',json={'phone':user['phone'],'password':user['password']},headers={'User-Agent':'QA current browser'})
 self.assertEqual(second.status_code,200,second.json);current={**user,'token':second.json['access_token']};path='/api/v1/users/me/sessions'
 inventory=self.client.get(path,headers=self.headers(current));self.assertEqual(inventory.status_code,200,inventory.json);self.assertTrue(inventory.json['can_revoke_others'])
 mine=[item for item in inventory.json['items'] if item['is_current']];self.assertEqual(len(mine),1);self.assertEqual(mine[0]['reported_client'],'QA current browser')
 self.assertNotIn('refresh_token',str(inventory.json));self.assertNotIn('access_token',str(inventory.json));self.assertNotIn('ip',inventory.json['items'][0])
 stranger=self.client.get(path,headers=self.headers(other));ids={item['id'] for item in stranger.json['items']};self.assertFalse(ids&{item['id'] for item in inventory.json['items']})
 self.assertEqual(self.client.get(path+'?user_id='+other['id'],headers=self.headers(current)).status_code,400)
 self.assertEqual(self.client.post(path+'/revoke-others',headers=self.headers(current),json={'confirm':False}).status_code,400)
 revoked=self.client.post(path+'/revoke-others',headers=self.headers(current),json={'confirm':True});self.assertEqual(revoked.status_code,200,revoked.json);self.assertTrue(revoked.json['current_session_preserved']);self.assertFalse(revoked.json['immediate_access_revocation'])
 self.assertEqual(self.client.post('/api/v1/auth/refresh',json={'refresh_token':first.json['refresh_token']}).status_code,401)
 refreshed=self.client.post('/api/v1/auth/refresh',json={'refresh_token':second.json['refresh_token']},headers={'User-Agent':'QA current browser'});self.assertEqual(refreshed.status_code,200,refreshed.json)
 remaining=self.client.get(path,headers=self.headers({**user,'token':refreshed.json['access_token']}));self.assertEqual(len(remaining.json['items']),1)
 self.assertEqual(self.client.get(path).status_code,401)
SessionIntegration.test_own_inventory_and_revoking_others_keeps_current_refresh=test_own_inventory_and_revoking_others_keeps_current_refresh

def test_scope_cannot_be_changed_and_audit_does_not_store_tokens(self):
 from app.db import transaction,rows
 user=self.user('homeowner');path='/api/v1/users/me/sessions'
 self.assertEqual(self.client.post(path+'/revoke-others',headers=self.headers(user),json={'confirm':True,'scope':'global'}).status_code,400)
 self.assertEqual(self.client.post(path+'/revoke-others',headers=self.headers(user),json={'confirm':True,'user_id':self.user()['id']}).status_code,400)
 response=self.client.post(path+'/revoke-others',headers=self.headers(user),json={'confirm':True});self.assertEqual(response.status_code,200,response.json)
 with self.app.app_context(),transaction() as c:
  logs=rows(c,"SELECT metadata FROM audit_log WHERE actor_id=:id AND action='other_refresh_sessions_revoked'",id=user['id'])
  self.assertEqual(len(logs),1);self.assertNotIn(user['token'],str(logs));self.assertNotIn(user['password'],str(logs))
SessionIntegration.test_scope_cannot_be_changed_and_audit_does_not_store_tokens=test_scope_cannot_be_changed_and_audit_does_not_store_tokens
