"""Own Auth session metadata and provider-backed revocation. No refresh tokens exposed."""
import base64,json,uuid
from datetime import datetime,timezone
from flask import Blueprint,g,request,jsonify
from .db import transaction,one,rows,audit,DomainError
from .live_auth import authenticated
from .providers import auth_request
from .idempotency import idempotent
bp=Blueprint('account_sessions',__name__)

def token_metadata():
    # authenticated() first validates this bearer with GoTrue. Claims are labels,
    # never authority to select another user's sessions or bypass provider checks.
    try:
        if len(g.access_token)>16384:return None,None
        parts=g.access_token.split('.')
        if len(parts)!=3:return None,None
        claims=json.loads(base64.urlsafe_b64decode(parts[1]+'='*((-len(parts[1]))%4)))
        if claims.get('sub')!=g.actor['id']:return None,None
        sid=str(uuid.UUID(claims['session_id']))
        expiry=claims.get('exp');expires=datetime.fromtimestamp(expiry,timezone.utc) if type(expiry) is int and 0<expiry<253402300799 else None
        return sid,expires
    except (ValueError,KeyError,TypeError,AttributeError):return None,None

def current_session(c,sid):
    if not sid:return None
    return one(c,"SELECT id FROM auth.sessions s WHERE id=:sid AND user_id=:uid AND((to_jsonb(s)->>'not_after') IS NULL OR CAST(to_jsonb(s)->>'not_after' AS timestamptz)>now())",sid=sid,uid=g.actor['id'])

@bp.get('/api/v1/users/me/sessions')
@authenticated
def sessions():
    if request.args:raise DomainError('validation_error','Session inventory only supports your current account.')
    sid,expiry=token_metadata()
    with transaction() as c:
        active=bool(current_session(c,sid))
        items=rows(c,"""SELECT s.id,s.created_at,to_jsonb(s)->>'refreshed_at' AS last_refreshed_at,
          to_jsonb(s)->>'not_after' AS refresh_session_expires_at,left(to_jsonb(s)->>'user_agent',512) AS reported_client
          FROM auth.sessions s WHERE user_id=:uid AND((to_jsonb(s)->>'not_after') IS NULL OR CAST(to_jsonb(s)->>'not_after' AS timestamptz)>now())
          ORDER BY(s.id=CAST(:sid AS uuid)) DESC NULLS LAST,s.created_at DESC,s.id LIMIT 51""",uid=g.actor['id'],sid=sid)
        audit(c,g.actor['id'],'account_sessions_viewed')
    return jsonify(items=[{**item,'is_current':str(item['id'])==sid if sid else None} for item in items[:50]],truncated=len(items)>50,
        current_access_expires_at=expiry,can_revoke_others=active,
        limitations=['These are Auth refresh sessions, not a list of SmartClamp hardware or proof of physical device identity.',
         'Client descriptions are reported metadata; last refresh is not proof of the last time a person used the site.',
         'Signing out others revokes their refresh sessions. Already-issued access tokens may remain usable until they expire.',
         'The action applies to all other refresh sessions, including any beyond the displayed 50.'])

@bp.post('/api/v1/users/me/sessions/revoke-others')
@authenticated
@idempotent
def revoke_others():
    data=request.get_json() or {}
    if set(data)!={'confirm'} or data['confirm'] is not True:raise DomainError('confirmation_required','Explicitly confirm signing out your other sessions.')
    sid,_=token_metadata()
    with transaction() as c:
        if not current_session(c,sid):raise DomainError('session_identity_unavailable','Sign in again before managing other sessions.',409)
        # Managed Auth owns the revocation semantics; never delete managed Auth rows.
        auth_request('logout?scope=others','POST',token=g.access_token)
        audit(c,g.actor['id'],'other_refresh_sessions_revoked',metadata={'current_session_id':sid,'immediate_access_revocation':False})
    return jsonify(status='other_refresh_sessions_revoked',current_session_preserved=True,immediate_access_revocation=False,
                   message='Your other refresh sessions were signed out. Existing access tokens may remain usable until expiry.')
