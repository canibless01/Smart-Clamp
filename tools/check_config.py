"""Validate launch configuration and optionally applied SQL without displaying secrets.
A successful check never qualifies merchants, electrical hardware or unfinished features.
"""
import argparse,hashlib,json,os,sys
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa,ec
root=Path(__file__).resolve().parents[1]

def validate(values,profile='full'):
    if profile not in ('auth','full'):raise ValueError('Unknown readiness profile')
    required=['DATABASE_URL','SUPABASE_URL','SUPABASE_ANON_KEY','APP_ORIGIN','LEGAL_TERMS_VERSION','LEGAL_PRIVACY_VERSION','AUTH_RATE_LIMIT_SECRET']
    if profile=='full':required+=['DEVICE_HMAC_ENCRYPTION_KEY','PAYSTACK_SECRET_KEY','VTPASS_API_KEY','VTPASS_SECRET_KEY','PAYMENT_FEE_BPS','PAYMENT_FIXED_FEE_KOBO','PLATFORM_MARKUP_BPS','REPORT_SIGNING_KEY_FILE']
    if profile=='full' and values.get('SMS_ENABLED')=='true':required+=['AT_USERNAME','AT_API_KEY','AT_SENDER_ID']
    if profile=='full' and values.get('EMAIL_ENABLED')=='true':required+=['RESEND_API_KEY','RESEND_WEBHOOK_SECRET','EMAIL_FROM','EMAIL_ENCRYPTION_KEY']
    if profile=='full' and values.get('OTA_ENABLED')=='true':required+=['OTA_SIGNING_KEY_FILE']
    if profile=='full' and values.get('WEB_PUSH_ENABLED')=='true':required+=['VAPID_PRIVATE_KEY_FILE','VAPID_SUBJECT','PUSH_ENCRYPTION_KEY']
    if profile=='full' and values.get('ONESIGNAL_EMAIL_ENABLED')=='true':required+=['ONESIGNAL_APP_ID','ONESIGNAL_REST_API_KEY']
    if profile=='full' and values.get('ONESIGNAL_PUSH_ENABLED')=='true':required+=['ONESIGNAL_APP_ID','ONESIGNAL_REST_API_KEY','PUSH_ENCRYPTION_KEY']
    missing=[name for name in required if not values.get(name)];invalid=[]
    if str(values.get('TRUSTED_PROXY_HOPS','0')) not in ('0','1','2'):invalid.append('TRUSTED_PROXY_HOPS must be 0, 1 or 2')
    sys.path.insert(0,str(root/'apps/api'))
    from app.auth_limits import settings as auth_limit_settings
    if values.get('AUTH_RATE_LIMIT_SECRET'):
        try:auth_limit_settings(values)
        except ValueError as exc:invalid.append(str(exc))
    if profile=='full':
        from app.platform_billing import worker_settings as platform_worker_settings
        try:platform_worker_settings(values)
        except ValueError as exc:invalid.append(str(exc))
        from app.subscription_quotes import configuration as billing_review_configuration
        from app.db import DomainError
        try:billing_review_configuration(values)
        except DomainError:invalid.append('Subscription plan mapping or quote-review bounds are invalid')
        from app.report_schedule import worker_settings as report_worker_settings
        try:report_worker_settings(values)
        except ValueError as exc:invalid.append(str(exc))
    for name in ('LEGAL_TERMS_VERSION','LEGAL_PRIVACY_VERSION'):
        if values.get(name) and (values[name].lower().startswith('preview') or len(values[name])>100):invalid.append(name+' must identify an approved published legal document, not a preview')
    if profile=='full' and not values.get('VTPASS_ELECTRICITY_SERVICES_JSON') and not values.get('VTPASS_ELECTRICITY_SERVICE_ID'):missing.append('VTPASS_ELECTRICITY_SERVICES_JSON (or single service ID)')
    for name in ['SUPABASE_URL','SUPABASE_AUTH_URL','APP_ORIGIN','AT_SMS_URL']:
        if values.get(name):
            u=urlparse(values[name])
            if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:invalid.append(name+' must use HTTPS without URL credentials, query or fragment')
            if name=='APP_ORIGIN' and u.path not in ('','/'):invalid.append('APP_ORIGIN must be an origin without a path')
    if values.get('DATABASE_URL') and not values['DATABASE_URL'].startswith(('postgresql://','postgresql+psycopg://','postgres://')):invalid.append('DATABASE_URL must be PostgreSQL')
    if values.get('DEVICE_HMAC_ENCRYPTION_KEY'):
        try:Fernet(values['DEVICE_HMAC_ENCRYPTION_KEY'].encode())
        except (ValueError,TypeError):invalid.append('DEVICE_HMAC_ENCRYPTION_KEY is not a Fernet key')
    if values.get('AUTOMATION_SCHEDULE_TEMPLATES_JSON'):
        from app.business_rules import validate as rule_validate
        from app.db import DomainError
        try:rule_validate('automation.schedule_templates',json.loads(values['AUTOMATION_SCHEDULE_TEMPLATES_JSON']))
        except (ValueError,TypeError,DomainError):invalid.append('AUTOMATION_SCHEDULE_TEMPLATES_JSON must contain valid named, non-overlapping weekly windows')
    if values.get('APPLIANCE_GUIDANCE_JSON'):
        from app.appliance_model import guidance_rules
        from app.db import DomainError
        try:guidance_rules(json.loads(values['APPLIANCE_GUIDANCE_JSON']))
        except (ValueError,TypeError,DomainError):invalid.append('APPLIANCE_GUIDANCE_JSON must contain valid bounded guidance rules and public HTTPS references')
    fees={}
    for name in ['PAYMENT_FEE_BPS','PAYMENT_FIXED_FEE_KOBO','PLATFORM_MARKUP_BPS']:
        if values.get(name):
            try:
                fees[name]=int(values[name])
                if fees[name]<0:raise ValueError()
            except (ValueError,TypeError):invalid.append(name+' must be a nonnegative integer')
    if fees.get('PAYMENT_FEE_BPS',0)+fees.get('PLATFORM_MARKUP_BPS',0)>=10000:invalid.append('Percentage fees must leave a positive electricity value')
    if values.get('VTPASS_ELECTRICITY_SERVICES_JSON'):
        try:
            services=json.loads(values['VTPASS_ELECTRICITY_SERVICES_JSON'])
            if not isinstance(services,list) or not services or any(not isinstance(s,dict) or set(s)!={'id','name'} or not isinstance(s['id'],str) or not s['id'] or not isinstance(s['name'],str) or not s['name'] for s in services) or len({s['id'] for s in services})!=len(services):raise ValueError()
        except (ValueError,TypeError,KeyError):invalid.append('VTPASS_ELECTRICITY_SERVICES_JSON must contain unique approved id/name entries')
    fingerprints=[]
    for name in ('REPORT_SIGNING_KEY_FILE','OTA_SIGNING_KEY_FILE'):
        if not values.get(name):continue
        try:
            path=Path(values[name]);key=serialization.load_pem_private_key(path.read_bytes(),password=None)
            if not isinstance(key,rsa.RSAPrivateKey) or key.key_size<3072:raise ValueError()
            if path.stat().st_mode&0o077:invalid.append(name+' must not be readable by other users or groups')
            fingerprints.append(key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo))
        except (OSError,ValueError,TypeError):invalid.append(name+' must identify a readable private RSA key of at least 3072 bits')
    if len(fingerprints)==2 and fingerprints[0]==fingerprints[1]:invalid.append('Report and firmware signing keys must be distinct')
    if values.get('PUSH_ENCRYPTION_KEY'):
        try:Fernet(values['PUSH_ENCRYPTION_KEY'].encode())
        except (ValueError,TypeError):invalid.append('PUSH_ENCRYPTION_KEY is not a Fernet key')
        if values['PUSH_ENCRYPTION_KEY']==values.get('DEVICE_HMAC_ENCRYPTION_KEY'):invalid.append('Push and device encryption keys must be distinct')
    if values.get('VAPID_SUBJECT') and not values['VAPID_SUBJECT'].startswith(('mailto:','https://')):invalid.append('VAPID_SUBJECT must identify an actual mailto or HTTPS operator contact')
    if values.get('VAPID_PRIVATE_KEY_FILE'):
        try:
            path=Path(values['VAPID_PRIVATE_KEY_FILE']);key=serialization.load_pem_private_key(path.read_bytes(),password=None)
            if not isinstance(key,ec.EllipticCurvePrivateKey) or not isinstance(key.curve,ec.SECP256R1):raise ValueError()
            if path.stat().st_mode&0o077:invalid.append('VAPID_PRIVATE_KEY_FILE must be private to its owner')
        except (OSError,ValueError,TypeError):invalid.append('VAPID_PRIVATE_KEY_FILE must identify a readable P-256 private key')
    if values.get('EMAIL_ENCRYPTION_KEY'):
        try:Fernet(values['EMAIL_ENCRYPTION_KEY'].encode())
        except (ValueError,TypeError):invalid.append('EMAIL_ENCRYPTION_KEY is not a Fernet key')
        if values['EMAIL_ENCRYPTION_KEY'] in (values.get('PUSH_ENCRYPTION_KEY'),values.get('DEVICE_HMAC_ENCRYPTION_KEY')):invalid.append('Email encryption key must be distinct')
    if values.get('RESEND_WEBHOOK_SECRET'):
        import base64
        try:
            secret=values['RESEND_WEBHOOK_SECRET']
            if not secret.startswith('whsec_') or not 16<=len(base64.b64decode(secret[6:],validate=True))<=128:raise ValueError()
        except (ValueError,TypeError):invalid.append('RESEND_WEBHOOK_SECRET must be the endpoint signing secret')
    if values.get('EMAIL_FROM'):
        from email.utils import parseaddr
        import re
        address=parseaddr(values['EMAIL_FROM'])[1]
        if '\r' in values['EMAIL_FROM'] or '\n' in values['EMAIL_FROM'] or not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',address):invalid.append('EMAIL_FROM must contain one verified sender address')
    for name,maximum in [('RESEND_DAILY_EMAIL_LIMIT',100),('RESEND_MONTHLY_EMAIL_LIMIT',3000)]:
        if values.get(name):
            try:
                if not 1<=int(values[name])<=maximum:raise ValueError()
            except (ValueError,TypeError):invalid.append(name+' must fit the configured free allowance')
    if values.get('VOLTAGE_WARNING_LOW_MV') or values.get('VOLTAGE_WARNING_HIGH_MV'):
        try:
            if not 0<int(values.get('VOLTAGE_WARNING_LOW_MV',''))<int(values.get('VOLTAGE_WARNING_HIGH_MV','')):raise ValueError()
        except (ValueError,TypeError):invalid.append('Voltage display advisory limits must both be positive millivolts with low below high')
    if values.get('ONESIGNAL_APP_ID'):
        import uuid
        try:uuid.UUID(values['ONESIGNAL_APP_ID'])
        except (ValueError,TypeError):invalid.append('ONESIGNAL_APP_ID must be an app UUID')
    for name in ('OTA_ENABLED','SMS_ENABLED','WEB_PUSH_ENABLED','EMAIL_ENABLED','ONESIGNAL_EMAIL_ENABLED','ONESIGNAL_PUSH_ENABLED','PLATFORM_SUBSCRIPTIONS_ENABLED','SHARED_PURCHASES_ENABLED'):
        if values.get(name) not in (None,'','true','false'):invalid.append(name+' must be lowercase true or false')
    return missing,invalid

def check_database(url):
    import psycopg
    failures=[]
    try:
        with psycopg.connect(url.replace('postgresql+psycopg://','postgresql://'),connect_timeout=5) as conn:
            conn.execute('SET TRANSACTION READ ONLY')
            applied=dict(conn.execute('SELECT name,sha256 FROM public.schema_migrations').fetchall())
            for path in sorted((root/'database/migrations').glob('*.sql')):
                if path.name not in applied:failures.append('Pending migration: '+path.name)
                elif applied[path.name]!=hashlib.sha256(path.read_bytes()).hexdigest():failures.append('Applied migration checksum differs: '+path.name)
    except psycopg.Error:failures.append('Database schema could not be verified. Check connectivity and run the migration tool; credentials were not logged.')
    return failures

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--database',action='store_true',help='Read-only validation of applied migration names/checksums');p.add_argument('--profile',choices=['auth','full'],default='full',help='Auth checks identity/backend inputs without requiring payment, metrology or notification credentials');a=p.parse_args()
    load_dotenv(root/'.env');load_dotenv(root/'apps/api/.env');missing,invalid=validate(os.environ,a.profile)
    for name in missing:print('Missing:',name)
    for name in invalid:print('Invalid:',name)
    db_errors=check_database(os.environ['DATABASE_URL']) if a.database and os.environ.get('DATABASE_URL') else []
    for error in db_errors:print(error)
    if not missing and not invalid and not db_errors:print(a.profile.capitalize()+' configuration formats'+(' and applied migration checksums' if a.database else '')+' passed. Merchant activation, actual hardware and remaining implementation/launch gates are not approved by this check.')
    sys.exit(1 if missing or invalid or db_errors else 0)
