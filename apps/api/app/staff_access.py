"""Out-of-band first owner bootstrap; subsequent role changes require a recently authenticated superadmin."""
import base64,hashlib,json,time
from flask import Blueprint,g,request,jsonify
from .db import transaction,one,rows,query,scalar,audit,DomainError,uuid_string
from .live_auth import authenticated,staff
from .idempotency import idempotent
bp=Blueprint('staff_access',__name__)
ROLES=('homeowner','landlord','tenant','installer','nepa_staff','internal_ops','internal_finance','internal_support','internal_engineering','internal_superadmin')
STAFF=tuple(role for role in ROLES if role not in ('homeowner','landlord','tenant'))
def lock(c):query(c,"SELECT pg_advisory_xact_lock(hashtextextended('staff-role-administration',0))")
def bootstrap(c,uid,apply=False):
    uid=uuid_string(uid);lock(c)
    profile=one(c,'SELECT id,role,onboarding_completed_at FROM profiles WHERE id=:uid FOR UPDATE',uid=uid)
    if not profile or not profile['onboarding_completed_at']:raise DomainError('profile_required','Create and complete this account in the app before bootstrapping it.',409)
    count=scalar(c,"SELECT count(*) FROM profiles WHERE role='internal_superadmin'")
    if count:raise DomainError('admin_exists','An administrator already exists. Use the authenticated staff-role editor.',409)
    if apply:
        query(c,"UPDATE profiles SET role='internal_superadmin',updated_at=now() WHERE id=:uid",uid=uid)
        audit(c,uid,'first_superadmin_bootstrapped',uid,{'previous_role':profile['role'],'source':'privileged_operator_command'})
    return {'user_id':uid,'previous_role':profile['role'],'role':'internal_superadmin' if apply else profile['role'],'applied':apply}
def recent_auth(token,now=None):
    # GoTrue already verified this exact bearer token in @authenticated. AMR survives
    # refresh; a newly issued/refreshed JWT iat must not substitute for fresh sign-in.
    try:
        encoded=token.split('.')[1];claims=json.loads(base64.urlsafe_b64decode(encoded+'='*((-len(encoded))%4)))
        now=time.time() if now is None else now
        return any(isinstance(a,dict) and a.get('method') in ('password','otp','oauth','totp','sso/saml') and type(a.get('timestamp')) is int and 0<=now-a['timestamp']<=300 for a in claims.get('amr',[]))
    except (ValueError,IndexError,TypeError,AttributeError):return False

def change_role(c,actor,uid,expected,new,reason):
    lock(c)
    current=one(c,'SELECT role FROM profiles WHERE id=:id',id=actor)
    if not current or current['role']!='internal_superadmin':raise DomainError('forbidden','Current superadmin access is required.',403)
    target=one(c,'SELECT id,role,onboarding_completed_at FROM profiles WHERE id=:id FOR UPDATE',id=uuid_string(uid))
    if not target or not target['onboarding_completed_at']:raise DomainError('not_found','Completed account not found.',404)
    if new not in ROLES or expected not in ROLES+('agent','referrer'):raise DomainError('invalid_role','Choose a supported launch role; deferred programmes cannot be enabled here.')
    if target['role']!=expected:raise DomainError('role_changed','This account role changed. Refresh before continuing.',409)
    if new==expected:raise DomainError('role_unchanged','This account already has that role.',409)
    if expected=='internal_superadmin' and new!='internal_superadmin' and scalar(c,"SELECT count(*) FROM profiles WHERE role='internal_superadmin'")<=1:raise DomainError('last_admin','The last administrator cannot be removed. Assign another independent administrator first.',409)
    query(c,'UPDATE profiles SET role=:role,updated_at=now() WHERE id=:id',role=new,id=target['id'])
    audit(c,actor,'staff_role_changed',target['id'],{'previous_role':expected,'new_role':new,'reason':reason})
    return {'user_id':target['id'],'role':new}

@bp.get('/api/v1/ops/staff')
@authenticated
def directory():
    staff('internal_superadmin');search=request.args.get('query','').strip()
    if set(request.args)-{'query'} or search and not 3<=len(search)<=150:raise DomainError('validation_error','Search using at least three characters, an email or an account ID.')
    with transaction() as c:
        items=rows(c,"SELECT id,full_name,email,phone,role FROM profiles WHERE onboarding_completed_at IS NOT NULL AND ((:search='' AND role=ANY(CAST(:roles AS user_role[]))) OR (:search<>'' AND (full_name ILIKE :pattern OR email ILIKE :pattern OR phone ILIKE :pattern OR id::text=:search))) ORDER BY full_name,id LIMIT 51",search=search,roles=list(STAFF),pattern='%'+search.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%')
        audit(c,g.actor['id'],'staff_directory_viewed',metadata={'query_hash':hashlib.sha256(search.encode()).hexdigest(),'count':min(50,len(items))})
    return jsonify(items=items[:50],more_available=len(items)>50,roles=list(ROLES),can_change_roles=recent_auth(g.access_token),qualification='One current role per account. Utility organization scopes, hardware commissioning and financial approval are separate grants.')

@bp.post('/api/v1/ops/staff/<user_id>/role')
@authenticated
@idempotent
def set_role(user_id):
    staff('internal_superadmin')
    if not recent_auth(g.access_token):raise DomainError('recent_signin_required','Sign in again before changing account roles. Refreshing the session does not renew this confirmation.',403)
    data=request.get_json() or {}
    if not isinstance(data,dict) or set(data)!={'expected_role','role','reason','confirmed'} or data['confirmed'] is not True or not isinstance(data.get('reason'),str) or not 10<=len(data['reason'].strip())<=1000:raise DomainError('confirmation_required','Explicitly confirm the role change and provide a reason (10–1000 characters).')
    with transaction() as c:result=change_role(c,g.actor['id'],user_id,data['expected_role'],data['role'],data['reason'].strip())
    return jsonify(result)
