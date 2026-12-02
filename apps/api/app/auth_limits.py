"""Cross-worker authentication throttles. No raw contact/IP/token is persisted."""
import hashlib,hmac,ipaddress,math
from flask import current_app,g,request
from .db import transaction,one,query,DomainError

GROUPS={
 'login':('LOGIN',30,10),
 'signup':('SIGNUP',10,5),
 'refresh':('REFRESH',120,None),
 'verify':('VERIFY',30,10),
 'recovery':('RECOVERY',10,5),
 'oauth':('OAUTH',30,None),
 'account':('ACCOUNT',30,None),
 'read':('READ',120,None),
}

def settings(config):
    secret=config.get('AUTH_RATE_LIMIT_SECRET','')
    if not isinstance(secret,str) or not 32<=len(secret)<=512:
        raise ValueError('AUTH_RATE_LIMIT_SECRET requires 32–512 characters')
    limits={}
    for group,(name,network,contact) in GROUPS.items():
        values=[]
        for suffix,default in [('NETWORK',network),('CONTACT',contact)]:
            if default is None:values.append(None);continue
            key='AUTH_RATE_'+name+'_'+suffix;raw=str(config.get(key,default))
            if not raw.isdigit() or not 1<=int(raw)<=10000:raise ValueError(key+' must be an integer from 1 to 10000')
            values.append(int(raw))
        limits[group]=values
    return secret.encode(),limits

def group_for(path):
    if not path.startswith('/api/v1/auth/'):return None
    if request.method=='GET':return 'read'
    if request.method!='POST':return None
    endpoint=path.removeprefix('/api/v1/auth/')
    if endpoint=='logout':return None # Never prevent a user from signing out.
    if endpoint in ('login','signup','refresh'):return endpoint
    if endpoint.startswith('oauth/'):return 'oauth'
    if endpoint.startswith('recovery'):return 'recovery'
    if endpoint=='verify' or endpoint.endswith('/verify'):return 'verify'
    return 'account'

def enforce():
    group=group_for(request.path)
    if group is None:return
    try:secret,limits=settings(current_app.config)
    except ValueError:raise DomainError('auth_security_unavailable','Sign-in security configuration is unavailable. Contact support.',503)
    # Forwarded headers are deliberately ignored. Only a trusted ingress may
    # rewrite REMOTE_ADDR; otherwise all clients share its network allowance.
    try:
        address=ipaddress.ip_address(request.remote_addr or '')
        network=str(ipaddress.ip_network(str(address)+'/64',strict=False)) if address.version==6 else str(address)
    except ValueError:network='unavailable'
    body=request.get_json(silent=True) or {}
    contact=str(body.get('email') or body.get('phone') or body.get('phone_or_email') or '').strip().lower()
    if '@' not in contact:contact=''.join(ch for ch in contact if ch in '0123456789')
    buckets=[('network',network,limits[group][0])]
    if contact and limits[group][1] is not None:buckets.append(('contact',contact[:1024],limits[group][1]))
    blocked=False;retry=1
    # Commit attempt counters even when the subsequent provider rejects input.
    # Atomic UPSERTs serialize a shared bucket across all API processes.
    with transaction() as c:
        for kind,value,limit in buckets:
            digest=hmac.new(secret,('auth-v1\0'+group+'\0'+kind+'\0'+value).encode(),hashlib.sha256).hexdigest()
            r=one(c,"""INSERT INTO auth_rate_buckets(bucket_hash,window_start,attempts,expires_at)
                VALUES(:key,date_trunc('minute',statement_timestamp()),1,date_trunc('minute',statement_timestamp())+interval '2 minutes')
                ON CONFLICT(bucket_hash) DO UPDATE SET
                  attempts=CASE WHEN auth_rate_buckets.window_start=date_trunc('minute',statement_timestamp()) THEN least(auth_rate_buckets.attempts+1,10001) ELSE 1 END,
                  window_start=date_trunc('minute',statement_timestamp()),expires_at=date_trunc('minute',statement_timestamp())+interval '2 minutes'
                RETURNING attempts,extract(epoch from window_start+interval '1 minute'-statement_timestamp()) AS retry""",key=digest)
            if r['attempts']>limit:blocked=True;retry=max(retry,math.ceil(r['retry']))
        # Bounded cleanup, indexed expiry. No external worker required for expiry.
        query(c,'DELETE FROM auth_rate_buckets WHERE bucket_hash IN (SELECT bucket_hash FROM auth_rate_buckets WHERE expires_at<now() ORDER BY expires_at LIMIT 100 FOR UPDATE SKIP LOCKED)')
    if blocked:
        g.auth_retry_after=retry
        raise DomainError('rate_limited',f'Too many sign-in requests. Try again in {retry} seconds. Your account is not permanently locked.',429)
