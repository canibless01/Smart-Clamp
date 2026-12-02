"""Real Auth: invitations force only new tenant setup, never trusted role changes."""
import secrets,uuid
from unittest.mock import patch
from test_api import LiveIntegration
from app.db import transaction,one,query
from app.providers import auth_request
from app.live_auth import legal_versions
class InvitationSetup(LiveIntegration):
 def invitation(self):
  owner=self.user('landlord')
  with self.app.app_context(),transaction() as c:
   building=one(c,"INSERT INTO buildings(landlord_id,name,address,meter_type) VALUES(:uid,'QA invite','QA','with_meter') RETURNING id",uid=owner['id'])['id']
   room=one(c,"INSERT INTO rooms(building_id,label) VALUES(:bid,'QA room') RETURNING id",bid=building)['id']
  response=self.client.post('/api/v1/rooms/'+str(room)+'/invitations',headers=self.headers(owner),json={});self.assertEqual(response.status_code,201,response.json)
  return response.json['invite_link'].split('token=')[1],room
 def consent(self):
  with self.app.app_context():return {'accepted_terms':True,**legal_versions()}
 def test_invited_signup_forces_tenant_and_does_not_accept_without_explicit_join(self):
  token,room=self.invitation();phone='+1555'+str(secrets.randbelow(9000000)+1000000)
  response=self.client.post('/api/v1/auth/signup',json={'invitation_token':token,'role':'landlord','phone':phone,'password':'QA-invited-password-42','full_name':'Invited tenant',**self.consent()})
  self.assertEqual(response.status_code,200,response.json);self.assertEqual(response.json['role'],'tenant')
  with self.app.app_context(),transaction() as c:self.assertIsNone(one(c,'SELECT accepted_at FROM invitations WHERE token=:t',t=token)['accepted_at'])
  user={'token':response.json['access_token']};joined=self.client.post('/api/v1/invitations/accept',headers=self.headers(user),json={'token':token});self.assertEqual(joined.status_code,200,joined.json)
  self.assertEqual(str(joined.json['room_id']),str(room))
 def test_external_identity_forced_setup_preserves_consent_and_trusted_roles(self):
  token,room=self.invitation()
  with self.app.app_context():result=auth_request('signup','POST',{'email':'invited-'+uuid.uuid4().hex+'@example.test','password':'QA-external-password-42'})
  headers=self.headers({'token':result['access_token']});body={'full_name':'Invited external identity','role':'homeowner','invitation_token':token,**self.consent()}
  rejected=self.client.post('/api/v1/auth/onboarding',headers=headers,json={**body,'accepted_terms':False});self.assertEqual(rejected.status_code,400)
  response=self.client.post('/api/v1/auth/onboarding',headers=headers,json=body);self.assertEqual(response.status_code,200,response.json);self.assertEqual(response.json['role'],'tenant')
  existing=self.user('landlord');response=self.client.post('/api/v1/auth/onboarding',headers=self.headers(existing),json=body);self.assertEqual(response.status_code,409,response.json)
  self.assertEqual(self.client.get('/api/v1/users/me/context',headers=self.headers(existing)).json['authorized_context']['role'],'landlord')
 def test_revoked_expired_and_consumed_invites_are_not_signup_authority(self):
  token,room=self.invitation()
  for mutation in ["revoked_at=now()","revoked_at=NULL,expires_at=now()-interval '1 minute'","expires_at=now()+interval '1 day',accepted_at=now()"]:
   with self.app.app_context(),transaction() as c:query(c,'UPDATE invitations SET '+mutation+' WHERE token=:t',t=token)
   with patch('app.live_auth.auth_request') as provider:
    response=self.client.post('/api/v1/auth/signup',json={'invitation_token':token});self.assertEqual(response.status_code,404,response.json);provider.assert_not_called()
for name in dir(LiveIntegration):
 if name.startswith('test_'):setattr(InvitationSetup,name,None)
del LiveIntegration
