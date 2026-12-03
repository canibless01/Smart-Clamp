"""Provider-verified plan review only. Paid checkout remains unavailable until lifecycle code exists."""
import hashlib,json,math,re,uuid
from flask import Blueprint,current_app,g,request,jsonify
from .db import transaction,one,query,audit,json_text,DomainError
from .live_auth import authenticated
from .business_rules import resolve
from .providers import paystack
bp=Blueprint('subscription_quotes',__name__)
TIERS=('basic','basic_pro','pro')
CADENCES={'monthly':(1,'monthly'),'quarterly':(3,'quarterly'),'yearly':(12,'annually')}

def configuration(config):
    try:
        mapping=json.loads(config.get('PAYSTACK_SUBSCRIPTION_PLANS_JSON') or '{}')
        if not isinstance(mapping,dict) or set(mapping)-set(TIERS):raise ValueError()
        for plans in mapping.values():
            if not isinstance(plans,dict) or set(plans)-set(CADENCES):raise ValueError()
            for code in plans.values():
                if code is not None and(not isinstance(code,str) or len(code)>80 or not re.fullmatch(r'PLN_[A-Za-z0-9]+',code)):raise ValueError()
        limits=[]
        for name,default,minimum,maximum in [('BILLING_QUOTE_TTL_SECONDS',900,60,1800),('BILLING_QUOTE_ATTEMPTS_PER_MINUTE',10,1,60)]:
            text=str(config.get(name,default))
            if not text.isdigit() or not minimum<=int(text)<=maximum:raise ValueError()
            limits.append(int(text))
    except (ValueError,TypeError):raise DomainError('billing_configuration_unavailable','Plan review is unavailable until the operator completes billing setup.',503)
    return mapping,*limits

def approved(c,plan,cadence):
    # Account offers currently match the public global price list. Regional/org
    # pricing is not silently inferred from a resident's first device.
    rules={name:resolve(c,'billing.'+name) for name in ('plan_prices','discount_bps','grace_days')}
    monthly=rules['plan_prices']['value'].get(plan);discount=0 if cadence=='monthly' else rules['discount_bps']['value'].get(cadence)
    if monthly is None or discount is None or rules['grace_days']['value'] is None:raise DomainError('billing_rules_unconfirmed','The operator has not confirmed this plan and billing period. No payment has started.',503)
    amount=(monthly*CADENCES[cadence][0]*(10000-discount)+5000)//10000
    if amount<=0:raise DomainError('billing_rules_unconfirmed','This billing period does not have an approved paid price.',503)
    return amount,{name:{key:rule.get(key) for key in ('key','value','source','id','version','scope_type','scope_ref')} for name,rule in rules.items()}

def view(row):
    return {key:row[key] for key in ('id','plan','cadence','amount_kobo','currency','expires_at')}|{'checkout_available':current_app.config.get('PLATFORM_SUBSCRIPTIONS_ENABLED')=='true','qualification':'A price review does not create a payment, recurring mandate, subscription entitlement or electricity credit.'}

@bp.get('/api/v1/users/me/subscription/options')
@authenticated
def options():
    mapping,_,_=configuration(current_app.config);items=[]
    with transaction() as c:
        for plan in TIERS:
            for cadence in CADENCES:
                try:amount,_=approved(c,plan,cadence)
                except DomainError as error:
                    if error.code!='billing_rules_unconfirmed':raise
                    continue
                if mapping.get(plan,{}).get(cadence):items.append({'plan':plan,'cadence':cadence,'amount_kobo':amount,'currency':'NGN','can_review':bool(current_app.config.get('PAYSTACK_SECRET_KEY'))})
    from .live_auth import verified_contacts
    return jsonify(items=items,checkout_available=any(item['can_review'] for item in items) and current_app.config.get('PLATFORM_SUBSCRIPTIONS_ENABLED')=='true',email_verified=bool(verified_contacts(getattr(g,'auth_user',{}))[1]),qualification='Approved global prices only. Paid checkout is not enabled by this review endpoint.')

@bp.post('/api/v1/users/me/subscription/quotes')
@authenticated
def quote():
    data=request.get_json() or {}
    if set(data)!={'plan','cadence'} or not isinstance(data.get('plan'),str) or not isinstance(data.get('cadence'),str) or data['plan'] not in TIERS or data['cadence'] not in CADENCES:raise DomainError('validation_error','Choose a supported plan and billing period.')
    key=request.headers.get('Idempotency-Key','')
    if not 1<=len(key)<=128:raise DomainError('idempotency_required','A unique Idempotency-Key is required for this plan review.')
    mapping,ttl,limit=configuration(current_app.config);plan=data['plan'];cadence=data['cadence'];code=mapping.get(plan,{}).get(cadence)
    if not code or not current_app.config.get('PAYSTACK_SECRET_KEY'):raise DomainError('billing_configuration_unavailable','The operator has not linked this billing period to a provider plan. No payment has started.',503)
    digest=hashlib.sha256(request.get_data()).hexdigest();qid=str(uuid.uuid4());uid=g.actor['id']
    with transaction() as c:
        query(c,"SELECT pg_advisory_xact_lock(hashtextextended(:key,0))",key='subscription-quote:'+uid)
        old=one(c,'SELECT * FROM subscription_quotes WHERE user_id=:uid AND request_key=:key',uid=uid,key=key)
        if old:
            if old['request_hash']!=digest:raise DomainError('idempotency_conflict','This review key was already used for different details.',409)
            return jsonify(view(old))
        attempts=one(c,"SELECT count(*) AS count,extract(epoch from min(created_at)+interval '1 minute'-now()) AS retry FROM audit_log WHERE actor_id=:uid AND action='subscription_quote_review_requested' AND created_at>now()-interval '1 minute'",uid=uid)
        if attempts['count']>=limit:
            retry=max(1,min(60,math.ceil(attempts['retry'])))
            g.auth_retry_after=retry;raise DomainError('rate_limited',f'Wait {retry} seconds before reviewing another plan. No payment has started.',429)
        amount,rules=approved(c,plan,cadence)
        audit(c,uid,'subscription_quote_review_requested',qid,{'plan':plan,'cadence':cadence})
    # No SQL transaction is held across the external provider read.
    try:response=paystack('plan/'+code)
    except DomainError:raise DomainError('billing_provider_unavailable','The billing provider could not confirm this plan. No payment has started. Try again later.',503)
    if not isinstance(response,dict) or not isinstance(response.get('data'),dict):raise DomainError('billing_provider_unavailable','The billing provider could not confirm this plan. No payment has started.',503)
    provider=response['data']
    if response.get('status') is not True or provider.get('plan_code')!=code or type(provider.get('id')) is not int or provider['id']<=0 or type(provider.get('amount')) is not int or provider['amount']!=amount or provider.get('currency')!='NGN' or provider.get('interval')!=CADENCES[cadence][1]:raise DomainError('billing_plan_mismatch','The provider plan does not match the approved price, currency and billing period. No payment has started.',409)
    with transaction() as c:
        query(c,"SELECT pg_advisory_xact_lock(hashtextextended(:key,0))",key='subscription-quote:'+uid)
        old=one(c,'SELECT * FROM subscription_quotes WHERE user_id=:uid AND request_key=:key',uid=uid,key=key)
        if old:
            if old['request_hash']!=digest:raise DomainError('idempotency_conflict','This review key was already used for different details.',409)
            return jsonify(view(old))
        current_amount,current_rules=approved(c,plan,cadence)
        if current_amount!=amount or current_rules!=rules:raise DomainError('billing_price_changed','Plan settings changed during review. Refresh and review the current price.',409)
        snapshot={'scope':'global','plan':plan,'cadence':cadence,'amount_kobo':amount,'currency':'NGN','provider_plan_code':code,'provider_plan_id':provider['id'],'rules':rules,'rounding':'nearest_kobo_half_up'}
        row=one(c,"""INSERT INTO subscription_quotes(id,user_id,request_key,request_hash,plan,cadence,amount_kobo,currency,provider_plan_code,provider_plan_id,snapshot,expires_at)
          VALUES(:id,:uid,:key,:hash,:plan,:cadence,:amount,'NGN',:code,:provider,CAST(:snapshot AS jsonb),now()+make_interval(secs=>:ttl)) RETURNING *""",id=qid,uid=uid,key=key,hash=digest,plan=plan,cadence=cadence,amount=amount,code=code,provider=provider['id'],snapshot=json_text(snapshot),ttl=ttl)
        audit(c,uid,'subscription_quote_created',qid,{'plan':plan,'cadence':cadence,'amount_kobo':amount})
    return jsonify(view(row)),201
