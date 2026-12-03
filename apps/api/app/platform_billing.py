"""Paystack-hosted recurring plans. No card authorization codes or electricity ledger writes."""
import calendar,hashlib,re,secrets,uuid
from datetime import datetime,timezone,timedelta
from urllib.parse import urlparse,urlencode
from zoneinfo import ZoneInfo
from flask import Blueprint,current_app,g,request,jsonify
from .db import transaction,one,rows,query,audit,json_text,uuid_string,DomainError
from .live_auth import authenticated,verified_contacts
from .providers import paystack
from .subscription_quotes import CADENCES
bp=Blueprint('platform_billing',__name__)
EVENTS={'subscription.create','subscription.disable','subscription.not_renew','invoice.update','invoice.payment_failed'}
CODE=re.compile(r'^[A-Za-z0-9._=-]{1,128}$')

def enabled():return current_app.config.get('PLATFORM_SUBSCRIPTIONS_ENABLED')=='true'
def date(value):
    try:
        result=datetime.fromisoformat(value.replace('Z','+00:00'))
        return result.astimezone(timezone.utc) if result.tzinfo else None
    except (ValueError,TypeError,AttributeError):return None

def months_after(start,months):
    local=start.astimezone(ZoneInfo('Africa/Lagos'));year,month=divmod(local.year*12+local.month-1+months,12)
    return local.replace(year=year,month=month+1,day=min(local.day,calendar.monthrange(year,month+1)[1])).astimezone(timezone.utc)

def identity(value):return value if isinstance(value,str) and CODE.fullmatch(value) else None

def number(value):
    if type(value) is int:return value if 0<value<2**63 else None
    if isinstance(value,str) and re.fullmatch(r'[0-9]{1,19}',value):return int(value) if 0<int(value)<2**63 else None
    return None

def matches_plan(data,quote):
    plan=data.get('plan_object') or data.get('plan')
    if isinstance(plan,dict):
        code=plan.get('plan_code');pid=number(plan.get('id'))
        return bool(code or pid) and (not code or code==quote['provider_plan_code']) and (not pid or pid==quote['provider_plan_id'])
    return plan==quote['provider_plan_code'] or number(plan)==quote['provider_plan_id']

def lock(c,uid):query(c,'SELECT pg_advisory_xact_lock(hashtextextended(:key,0))',key='platform-billing:'+str(uid))

def effective_tier(c,profile,now=None):
    account=one(c,'SELECT plan,paid_until,grace_days,review_required FROM platform_accounts WHERE user_id=:uid',uid=profile['id'])
    if not account:return profile['subscription_tier']
    return account['plan'] if not account['review_required'] and account['paid_until']+timedelta(days=account['grace_days'])>(now or datetime.now(timezone.utc)) else 'free'

def account_view(c,uid):
    account=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid',uid=uid)
    pending=one(c,"SELECT id,state,last_error FROM platform_checkouts WHERE user_id=:uid AND state IN('initializing','pending','unknown','needs_review') ORDER BY created_at DESC LIMIT 1",uid=uid)
    if not account:
        profile=one(c,'SELECT subscription_tier FROM profiles WHERE id=:uid',uid=uid);tier=profile['subscription_tier'] if profile else 'free'
        return {'plan':tier,'status':'not_subscribed' if tier=='free' else 'managed_grant','renewal':'unknown','paid_until':None,'pending_checkout':dict(pending) if pending else None,'version':0,'can_start_checkout':tier=='free' and not pending}
    now=datetime.now(timezone.utc);status='needs_review' if account['review_required'] else 'active' if account['paid_until']>now else 'grace' if account['paid_until']+timedelta(days=account['grace_days'])>now else 'expired'
    renewal='on' if account['provider_status'] in ('active','attention') else 'off' if account['provider_status'] in ('non-renewing','cancelled','complete','inactive') else 'unknown'
    return {**{key:account[key] for key in ('plan','cadence','paid_until','provider_status','next_payment_at','last_checked_at','last_error','version')},'status':status,'renewal':renewal,'can_start_checkout':not pending and not account['review_required'] and account['paid_until']<=now and renewal=='off','can_manage':bool(account['subscription_code']),'pending_checkout':dict(pending) if pending else None,
      'qualification':'Each verified charge adds the agreed calendar period from confirmation or remaining paid time. Electricity credit and local protection are separate. Renewal state is reported by the provider.'}

def checkout_view(row):return {key:row[key] for key in ('id','state','checkout_url','last_error','created_at')}|{'payment_confirmed':row['state']=='paid'}

def verify_plan(quote):
    try:result=paystack('plan/'+quote['provider_plan_code'])
    except DomainError:raise DomainError('billing_provider_unavailable','The provider could not confirm the current plan. No new payment has started.',503)
    data=result.get('data') if isinstance(result,dict) else None
    if not isinstance(data,dict) or result.get('status') is not True or data.get('plan_code')!=quote['provider_plan_code'] or number(data.get('id'))!=quote['provider_plan_id'] or type(data.get('amount')) is not int or data['amount']!=quote['amount_kobo'] or data.get('currency')!='NGN' or data.get('interval')!=CADENCES[quote['cadence']][1]:raise DomainError('billing_plan_mismatch','This provider plan changed. Review the current plan before paying.',409)

@bp.post('/api/v1/users/me/subscription/checkout')
@authenticated
def checkout():
    data=request.get_json() or {}
    if not isinstance(data,dict) or set(data)!={'quote_id','accept_recurring'} or data['accept_recurring'] is not True:raise DomainError('billing_consent_required','Review and explicitly agree to the price and recurring billing before continuing.')
    qid=uuid_string(data['quote_id']);uid=g.actor['id']
    with transaction() as c:
        quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id AND user_id=:uid',id=qid,uid=uid)
        if not quote:raise DomainError('not_found','Plan review not found.',404)
        old=one(c,'SELECT * FROM platform_checkouts WHERE quote_id=:id AND user_id=:uid',id=qid,uid=uid)
        if old:return jsonify(checkout_view(old)),202
        if not enabled():raise DomainError('subscription_checkout_unavailable','Platform billing has not been enabled by the operator.',503)
        if quote['expires_at']<=datetime.now(timezone.utc):raise DomainError('quote_expired','This plan review expired. Review the current price before paying.',409)
    _,email=verified_contacts(getattr(g,'auth_user',{}))
    if not email:raise DomainError('verified_email_required','Add a verified email in Settings before setting up recurring billing.',409)
    origin=current_app.config.get('APP_ORIGIN','').rstrip('/');parsed=urlparse(origin)
    if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or not parsed.hostname or parsed.scheme!='https' and not(current_app.testing and parsed.scheme=='http' and parsed.hostname in('localhost','127.0.0.1')):raise DomainError('billing_configuration_unavailable','The billing return address is not configured.',503)
    verify_plan(quote)
    with transaction() as c:
        lock(c,uid)
        old=one(c,'SELECT * FROM platform_checkouts WHERE quote_id=:id AND user_id=:uid',id=qid,uid=uid)
        if old:return jsonify(checkout_view(old)),202
        active=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid',uid=uid)
        if active and(active['review_required'] or active['paid_until']>datetime.now(timezone.utc) or active['provider_status'] not in('non-renewing','cancelled','complete','inactive')):raise DomainError('subscription_already_managed','Manage your current plan first. A different plan can start after the paid period ends and renewal is stopped.',409)
        if not active and g.actor['subscription_tier']!='free':raise DomainError('managed_plan_review','Your current platform access is managed by SmartClamp. Contact support before changing it.',409)
        if one(c,"SELECT id FROM platform_checkouts WHERE user_id=:uid AND state IN('initializing','pending','unknown','needs_review')",uid=uid):raise DomainError('checkout_pending','An existing plan payment still needs confirmation. Check it before starting another.',409)
        if quote['expires_at']<=datetime.now(timezone.utc):raise DomainError('quote_expired','This plan review expired. Review the current price.',409)
        email_hash=hashlib.sha256(email.lower().encode()).hexdigest()
        query(c,'INSERT INTO platform_billing_contacts(email_hash,user_id) VALUES(:email,:uid) ON CONFLICT(email_hash) DO NOTHING',email=email_hash,uid=uid)
        contact=one(c,'SELECT user_id FROM platform_billing_contacts WHERE email_hash=:email FOR UPDATE',email=email_hash)
        if str(contact['user_id'])!=str(uid):raise DomainError('billing_contact_review','This billing contact needs an account-ownership review before a new payment can start.',409)
        pid=str(uuid.uuid4());reference='scp-'+secrets.token_hex(20)
        query(c,"INSERT INTO platform_checkouts(id,user_id,quote_id,provider_reference,email_hash,state) VALUES(:id,:uid,:quote,:reference,:email,'initializing')",id=pid,uid=uid,quote=qid,reference=reference,email=hashlib.sha256(email.lower().encode()).hexdigest())
        audit(c,uid,'platform_recurring_consent',pid,{'quote_id':qid,'amount_kobo':quote['amount_kobo'],'currency':'NGN','cadence':quote['cadence'],'notice_version':'platform-recurring-v1','electricity_separate':True})
    try:
        response=paystack('transaction/initialize','POST',{'email':email,'amount':quote['amount_kobo'],'currency':'NGN','plan':quote['provider_plan_code'],'channels':['card'],'reference':reference,'callback_url':origin+'/settings/subscription?purchase='+pid,'metadata':{'platform_checkout_id':pid}})
        result=response.get('data') if isinstance(response,dict) else None;url=result.get('authorization_url') if isinstance(result,dict) else None;parsed=urlparse(url if isinstance(url,str) else '')
        if not isinstance(response,dict) or response.get('status') is not True or not isinstance(result,dict) or result.get('reference')!=reference or not isinstance(url,str) or len(url)>2048 or parsed.scheme!='https' or parsed.hostname!='checkout.paystack.com' or parsed.username or parsed.password:raise DomainError('invalid_billing_response','The provider checkout could not be confirmed.',503)
        with transaction() as c:query(c,"UPDATE platform_checkouts SET state='pending',checkout_url=:url,updated_at=now() WHERE id=:id AND state='initializing'",id=pid,url=url)
    except DomainError:
        with transaction() as c:query(c,"UPDATE platform_checkouts SET state='unknown',last_error='initialization_unconfirmed',updated_at=now() WHERE id=:id AND state='initializing'",id=pid)
    with transaction() as c:return jsonify(checkout_view(one(c,'SELECT * FROM platform_checkouts WHERE id=:id',id=pid))),202

def apply_charge(uid,quote,reference,data,checkout_id=None):
    customer=data.get('customer') or {};code=identity(customer.get('customer_code')) if isinstance(customer,dict) else None;customer_id=number(customer.get('id')) if isinstance(customer,dict) else None
    if not code or not code.startswith('CUS_'):raise DomainError('billing_customer_mismatch','The provider customer is not confirmed.',409)
    if not matches_plan(data,quote) or data.get('reference')!=reference or data.get('status')!='success' or type(data.get('amount')) is not int or data['amount']!=quote['amount_kobo'] or data.get('currency')!='NGN' or not code or not customer_id:raise DomainError('billing_payment_mismatch','This payment needs a billing review before access can be changed.',409)
    with transaction() as c:
        lock(c,uid)
        if one(c,'SELECT id FROM payments WHERE provider_reference=:ref',ref=reference):raise DomainError('billing_payment_purpose_mismatch','This payment belongs to electricity, not a platform plan.',409)
        if one(c,'SELECT provider_reference FROM platform_charges WHERE provider_reference=:ref',ref=reference):return
        if one(c,'SELECT user_id FROM platform_accounts WHERE customer_code=:code AND user_id<>:uid',code=code,uid=uid):raise DomainError('billing_customer_mismatch','The provider customer requires an ownership review.',409)
        old=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid FOR UPDATE',uid=uid)
        if old and old['plan']!=quote['plan'] and old['paid_until']>datetime.now(timezone.utc):raise DomainError('billing_payment_review','This payment overlaps another plan and requires review.',409)
        if checkout_id:
            intent=one(c,'SELECT * FROM platform_checkouts WHERE id=:id AND user_id=:uid FOR UPDATE',id=checkout_id,uid=uid)
            if old and str(old['checkout_id'])!=str(checkout_id):
                current_intent=one(c,'SELECT created_at FROM platform_checkouts WHERE id=:id',id=old['checkout_id'])
                if old['paid_until']>datetime.now(timezone.utc) or not intent or intent['created_at']<=current_intent['created_at']:raise DomainError('billing_payment_review','A late payment overlaps another subscription and requires review.',409)
            email=customer.get('email')
            if not intent or not isinstance(email,str) or hashlib.sha256(email.strip().lower().encode()).hexdigest()!=intent['email_hash']:raise DomainError('billing_customer_mismatch','The provider customer does not match the confirmed checkout.',409)
        elif not old or old['customer_code']!=code or old['customer_id']!=customer_id or str(old['quote_id'])!=str(quote['id']):raise DomainError('billing_customer_mismatch','The renewal does not match the current subscription.',409)
        now=datetime.now(timezone.utc);start=max(now,old['paid_until']) if old and old['plan']==quote['plan'] else now;end=months_after(start,CADENCES[quote['cadence']][0]);paid=date(data.get('paid_at') or data.get('paidAt'))
        facts={'reference':reference,'amount':data['amount'],'currency':'NGN','customer_code':code,'customer_id':customer_id,'paid_at':paid.isoformat() if paid else None}
        digest=hashlib.sha256(json_text(facts).encode()).hexdigest();grace=quote['snapshot']['rules']['grace_days']['value']
        query(c,"INSERT INTO platform_charges(provider_reference,user_id,quote_id,amount_kobo,currency,paid_at,service_start,service_end,evidence_hash) VALUES(:ref,:uid,:quote,:amount,'NGN',:paid,:start,:end,:hash)",ref=reference,uid=uid,quote=quote['id'],amount=quote['amount_kobo'],paid=paid,start=start,end=end,hash=digest)
        if checkout_id:
            query(c,"UPDATE platform_checkouts SET state='paid',last_error=NULL,updated_at=now() WHERE id=:id",id=checkout_id)
            query(c,"""INSERT INTO platform_accounts(user_id,quote_id,checkout_id,plan,cadence,customer_code,customer_id,paid_until,grace_days)
              VALUES(:uid,:quote,:checkout,:plan,:cadence,:code,:customer,:end,:grace)
              ON CONFLICT(user_id) DO UPDATE SET quote_id=excluded.quote_id,checkout_id=excluded.checkout_id,plan=excluded.plan,cadence=excluded.cadence,customer_code=excluded.customer_code,customer_id=excluded.customer_id,paid_until=excluded.paid_until,grace_days=excluded.grace_days,subscription_code=NULL,provider_status=NULL,next_payment_at=NULL,review_required=false,last_error=NULL,version=platform_accounts.version+1,next_check_at=now(),scan_until=NULL,scan_page=1""",uid=uid,quote=quote['id'],checkout=checkout_id,plan=quote['plan'],cadence=quote['cadence'],code=code,customer=customer_id,end=end,grace=grace)
        else:query(c,'UPDATE platform_accounts SET paid_until=:end,last_error=NULL,version=version+1 WHERE user_id=:uid',uid=uid,end=end)
        query(c,'UPDATE profiles SET subscription_tier=:plan,updated_at=now() WHERE id=:uid',uid=uid,plan=quote['plan'])
        audit(c,None,'platform_payment_verified',None,{'user_id':str(uid),'reference':reference,'amount_kobo':quote['amount_kobo'],'service_end':end.isoformat()})
        from .work import notify
        notify(c,uid,'platform.payment_confirmed','Your platform plan payment is confirmed. Electricity credit remains separate.','platform-charge:'+reference,channels=['email','push'])

def reconcile_checkout(pid):
    with transaction() as c:
        item=one(c,'SELECT * FROM platform_checkouts WHERE id=:id',id=pid)
        if not item or item['state']=='paid':return
        quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id',id=item['quote_id'])
    try:
        response=paystack('transaction/verify/'+item['provider_reference']);data=response.get('data') if isinstance(response,dict) else None
        if not isinstance(data,dict) or response.get('status') is not True:raise DomainError('billing_provider_unavailable','Payment confirmation is unavailable.',503)
        if data.get('status')=='success':apply_charge(item['user_id'],quote,item['provider_reference'],data,item['id'])
        else:
            state='failed' if data.get('status') in('failed','abandoned','reversed') else 'pending'
            with transaction() as c:query(c,"UPDATE platform_checkouts SET state=:state,next_check_at=now()+interval '30 seconds',updated_at=now() WHERE id=:id AND state<>'paid'",id=pid,state=state)
    except DomainError as error:
        with transaction() as c:query(c,"UPDATE platform_checkouts SET state=:state,last_error=:error,next_check_at=now()+interval '60 seconds',updated_at=now() WHERE id=:id AND state<>'paid'",id=pid,state='needs_review' if error.status==409 else 'unknown',error=error.code)

@bp.get('/api/v1/users/me/subscription/checkouts/<purchase_id>')
@authenticated
def purchase(purchase_id):
    pid=uuid_string(purchase_id)
    with transaction() as c:
        if not one(c,'SELECT id FROM platform_checkouts WHERE id=:id AND user_id=:uid',id=pid,uid=g.actor['id']):raise DomainError('not_found','Plan payment not found.',404)
    reconcile_checkout(pid)
    with transaction() as c:return jsonify(checkout_view(one(c,'SELECT * FROM platform_checkouts WHERE id=:id',id=pid)))

def sync_account(uid):
    with transaction() as c:
        account=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid',uid=uid)
        if not account:return
        quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id',id=account['quote_id']);intent=one(c,'SELECT created_at FROM platform_checkouts WHERE id=:id',id=account['checkout_id'])
    if account['subscription_code']:
        response=paystack('subscription/'+account['subscription_code']);data=response.get('data') if isinstance(response,dict) else None
    else:
        response=paystack('subscription?'+urlencode({'customer':account['customer_id'],'plan':quote['provider_plan_id'],'perPage':100}));items=response.get('data') if isinstance(response,dict) else None
        candidates=[item for item in items if isinstance(item,dict) and date(item.get('createdAt') or item.get('created_at')) and date(item.get('createdAt') or item.get('created_at'))>=intent['created_at']] if isinstance(items,list) else []
        if len(candidates)!=1:raise DomainError('billing_subscription_unconfirmed','Recurring billing setup still needs provider confirmation.',503)
        data=candidates[0]
    customer=data.get('customer') if isinstance(data,dict) else None;plan=data.get('plan') if isinstance(data,dict) else None
    if not isinstance(data,dict) or response.get('status') is not True or not isinstance(customer,dict) or not isinstance(plan,dict) or customer.get('customer_code')!=account['customer_code'] or number(customer.get('id'))!=account['customer_id'] or plan.get('plan_code')!=quote['provider_plan_code'] or number(plan.get('id'))!=quote['provider_plan_id'] or type(data.get('amount')) is not int or data['amount']!=quote['amount_kobo'] or not identity(data.get('subscription_code')) or not data['subscription_code'].startswith('SUB_'):raise DomainError('billing_subscription_mismatch','The provider subscription requires review.',409)
    status=data.get('status') if data.get('status') in('active','attention','non-renewing','cancelled','complete','inactive') else 'unknown'
    with transaction() as c:
        lock(c,uid);current=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid FOR UPDATE',uid=uid)
        if not current or current['version']!=account['version'] or current['quote_id']!=account['quote_id']:return
        prior=one(c,'SELECT user_id FROM platform_subscription_links WHERE subscription_code=:code',code=data['subscription_code'])
        if prior and str(prior['user_id'])!=str(uid):raise DomainError('billing_subscription_mismatch','This subscription binding needs review.',409)
        query(c,"""INSERT INTO platform_subscription_links(subscription_code,user_id,quote_id,checkout_id,customer_code,customer_id)
          VALUES(:code,:uid,:quote,:checkout,:customer,:cid) ON CONFLICT(subscription_code) DO NOTHING""",code=data['subscription_code'],uid=uid,quote=quote['id'],checkout=account['checkout_id'],customer=account['customer_code'],cid=account['customer_id'])
        query(c,"UPDATE platform_accounts SET subscription_code=:code,provider_status=:status,next_payment_at=:next,last_checked_at=now(),next_check_at=now()+interval '5 minutes',last_error=NULL WHERE user_id=:uid",uid=uid,code=data['subscription_code'],status=status,next=date(data.get('next_payment_date')))

@bp.post('/api/v1/users/me/subscription/refresh')
@authenticated
def refresh():
    try:sync_account(g.actor['id'])
    except DomainError as error:
        with transaction() as c:query(c,"UPDATE platform_accounts SET last_error=:error,next_check_at=now()+interval '60 seconds' WHERE user_id=:uid",uid=g.actor['id'],error=error.code)
    with transaction() as c:return jsonify(account_view(c,g.actor['id']))

@bp.get('/api/v1/users/me/subscription/charges')
@authenticated
def charges():
    before=request.args.get('before')
    if set(request.args)-{'before'} or before is not None and not identity(before):raise DomainError('validation_error','Use the payment history links to load older records.')
    with transaction() as c:
        pivot=one(c,'SELECT verified_at,provider_reference FROM platform_charges WHERE user_id=:uid AND provider_reference=:ref',uid=g.actor['id'],ref=before) if before else None
        if before and not pivot:raise DomainError('not_found','Payment history position not found.',404)
        bounds=' AND (h.verified_at,h.provider_reference)<(:at,:before)' if pivot else ''
        history=rows(c,"""SELECT h.provider_reference,h.amount_kobo,h.currency,h.paid_at,h.verified_at,h.service_start,h.service_end,q.plan,q.cadence
          FROM platform_charges h JOIN subscription_quotes q ON q.id=h.quote_id
          WHERE h.user_id=:uid"""+bounds+" ORDER BY h.verified_at DESC,h.provider_reference DESC LIMIT 21",uid=g.actor['id'],before=before,at=pivot['verified_at'] if pivot else None)
    return jsonify(items=history[:20],next_cursor=history[19]['provider_reference'] if len(history)>20 else None,qualification='Verified platform charges only. Electricity payments are separate; this is not a tax invoice or a refund status.')

@bp.post('/api/v1/users/me/subscription/manage')
@authenticated
def manage():
    if request.get_json(silent=True) not in (None,{}):raise DomainError('validation_error','Billing management applies only to your current account.')
    try:sync_account(g.actor['id'])
    except DomainError as error:raise DomainError('billing_management_unavailable','The provider has not confirmed billing management. No cancellation has been confirmed. Retry or contact support.',error.status)
    with transaction() as c:account=one(c,'SELECT * FROM platform_accounts WHERE user_id=:uid',uid=g.actor['id'])
    if not account or not account['subscription_code']:raise DomainError('billing_subscription_unconfirmed','Wait for provider confirmation before managing recurring billing.',409)
    result=paystack('subscription/'+account['subscription_code']+'/manage/link');data=result.get('data') if isinstance(result,dict) else None;url=data.get('link') if isinstance(data,dict) else None;parsed=urlparse(url if isinstance(url,str) else '')
    if not isinstance(result,dict) or result.get('status') is not True or not isinstance(url,str) or len(url)>4096 or parsed.scheme!='https' or parsed.hostname!='paystack.com' or not parsed.path.startswith('/manage/subscriptions/') or parsed.username or parsed.password:raise DomainError('billing_management_unavailable','The secure billing-management link could not be confirmed.',503)
    audit_data={'subscription_code':account['subscription_code']}
    with transaction() as c:audit(c,g.actor['id'],'platform_management_opened',None,audit_data)
    return jsonify(url=url,qualification='Change your card or stop renewal securely with Paystack. This response does not itself confirm cancellation.')

def enqueue_event(payload,raw):
    kind=payload.get('event');data=payload.get('data')
    if not isinstance(kind,str) or kind not in EVENTS|{'charge.success'} or not isinstance(data,dict):return False
    sub=data.get('subscription') or {};sub=sub if isinstance(sub,dict) else {'subscription_code':sub}
    customer=data.get('customer') or sub.get('customer') or {};customer=customer if isinstance(customer,dict) else {'customer_code':customer}
    plan=data.get('plan') or sub.get('plan') or {};plan=plan if isinstance(plan,dict) else {'id':number(plan),'plan_code':identity(plan)}
    tx=data.get('transaction');reference=identity(data.get('reference')) if kind=='charge.success' else identity(tx.get('reference')) if isinstance(tx,dict) else None
    transaction_id=number(tx.get('id')) if isinstance(tx,dict) else number(tx)
    subcode=identity(sub.get('subscription_code') or data.get('subscription_code'));customer_code=identity(customer.get('customer_code'));plan_id=number(plan.get('id'));plan_code=identity(plan.get('plan_code'))
    with transaction() as c:
        if kind=='charge.success' and reference and one(c,'SELECT id FROM payments WHERE provider_reference=:ref',ref=reference):return False
        known=one(c,'SELECT id FROM platform_checkouts WHERE provider_reference=:ref',ref=reference) if reference else None
        if not known and subcode:known=one(c,'SELECT user_id FROM platform_subscription_links WHERE subscription_code=:code',code=subcode)
        if not known and customer_code:
            known=one(c,"SELECT a.user_id FROM platform_accounts a JOIN subscription_quotes q ON q.id=a.quote_id WHERE a.customer_code=:customer AND(q.provider_plan_id=:pid OR q.provider_plan_code=:code)",customer=customer_code,pid=plan_id,code=plan_code)
        if not known and kind=='subscription.create' and(plan_id or plan_code):known=one(c,"SELECT p.id FROM platform_checkouts p JOIN subscription_quotes q ON q.id=p.quote_id WHERE p.state IN('initializing','pending','unknown','paid') AND(q.provider_plan_id=:pid OR q.provider_plan_code=:code) LIMIT 1",pid=plan_id,code=plan_code)
        if not known:return False
        query(c,"""INSERT INTO platform_billing_inbox(body_hash,kind,reference,transaction_id,subscription_code,customer_code,plan_id,plan_code)
            VALUES(:hash,:kind,:ref,:tx,:sub,:customer,:plan,:code) ON CONFLICT(body_hash) DO NOTHING""",hash=hashlib.sha256(raw).hexdigest(),kind=kind,ref=reference,tx=transaction_id,sub=subcode,customer=customer_code,plan=plan_id,code=plan_code)
    return True

def process_event(row):
    with transaction() as c:
        checkout=one(c,'SELECT id FROM platform_checkouts WHERE provider_reference=:ref',ref=row['reference']) if row['reference'] else None
        account=one(c,'SELECT a.*,q.provider_plan_id,q.provider_plan_code FROM platform_accounts a JOIN subscription_quotes q ON q.id=a.quote_id WHERE a.subscription_code=:sub OR(a.customer_code=:customer AND(q.provider_plan_id=:plan OR q.provider_plan_code=:code)) LIMIT 1',sub=row['subscription_code'],customer=row['customer_code'],plan=row['plan_id'],code=row['plan_code'])
    if checkout:
        reconcile_checkout(checkout['id'])
        with transaction() as c:
            checked=one(c,'SELECT state FROM platform_checkouts WHERE id=:id',id=checkout['id'])
            account=one(c,'SELECT a.* FROM platform_accounts a JOIN platform_checkouts p ON p.user_id=a.user_id WHERE p.id=:id',id=checkout['id'])
        if not checked or checked['state']!='paid':raise DomainError('billing_payment_unconfirmed','The checkout still requires confirmation or review.',409)
    if account and row['subscription_code'] and account['subscription_code'] and row['subscription_code']!=account['subscription_code']:raise DomainError('billing_subscription_mismatch','This event belongs to another subscription and needs review.',409)
    if not account:raise DomainError('billing_binding_pending','The subscription customer is not yet confirmed.',409)
    if row['kind'] in ('invoice.update','charge.success') and(row['reference'] or row['transaction_id']):
        response=paystack('transaction/verify/'+row['reference'] if row['reference'] else 'transaction/'+str(row['transaction_id']));data=response.get('data') if isinstance(response,dict) else None
        if not isinstance(response,dict) or response.get('status') is not True or not isinstance(data,dict):raise DomainError('billing_provider_unavailable','The invoice payment is not confirmed.',503)
        if data.get('status')=='success':
            reference=identity(data.get('reference'))
            if not reference:raise DomainError('billing_payment_mismatch','The invoice transaction reference is unavailable.',409)
            with transaction() as c:quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id',id=account['quote_id'])
            apply_charge(account['user_id'],quote,reference,data)
    try:sync_account(account['user_id'])
    except DomainError as error:
        with transaction() as c:query(c,'UPDATE platform_accounts SET last_error=:error,next_check_at=now()+interval \'60 seconds\' WHERE user_id=:uid',uid=account['user_id'],error=error.code)
        if row['kind'] in ('subscription.create','subscription.disable','subscription.not_renew'):raise
    if row['kind']=='invoice.payment_failed':
        with transaction() as c:
            query(c,"UPDATE platform_accounts SET last_error='renewal_payment_failed' WHERE user_id=:uid",uid=account['user_id'])
            from .work import notify
            notify(c,account['user_id'],'platform.renewal_failed','A platform-plan renewal payment failed. Review your card with Paystack; electricity credit is unchanged.','platform-failed:'+row['body_hash'],channels=['email','push'])

def recover_payments(uid):
    """One small fixed-window page per worker visit; repeat historical scans for late success.

    A list entry is discovery only. The individual provider verification, customer,
    contract plan, amount and electricity-purpose checks still guard every grant.
    """
    with transaction() as c:
        lock(c,uid)
        account=one(c,"UPDATE platform_accounts SET scan_until=coalesce(scan_until,now()) WHERE user_id=:uid RETURNING *",uid=uid)
        if not account:return
        quote=one(c,'SELECT * FROM subscription_quotes WHERE id=:id',id=account['quote_id'])
        intent=one(c,'SELECT created_at FROM platform_checkouts WHERE id=:id',id=account['checkout_id'])
    response=paystack('transaction?'+urlencode({'customer':account['customer_id'],'status':'success','from':intent['created_at'].isoformat(),'to':account['scan_until'].isoformat(),'perPage':5,'page':account['scan_page']}))
    items=response.get('data') if isinstance(response,dict) else None
    if not isinstance(response,dict) or response.get('status') is not True or not isinstance(items,list) or len(items)>5:raise DomainError('billing_recovery_unavailable','Payment history could not be confirmed.',503)
    for item in items:
        reference=identity(item.get('reference')) if isinstance(item,dict) else None
        if not reference:raise DomainError('billing_recovery_unavailable','A provider history reference could not be confirmed.',503)
        with transaction() as c:
            if one(c,'SELECT provider_reference FROM platform_charges WHERE provider_reference=:ref',ref=reference) or one(c,'SELECT id FROM payments WHERE provider_reference=:ref',ref=reference):continue
        verified=paystack('transaction/verify/'+reference);data=verified.get('data') if isinstance(verified,dict) else None
        if not isinstance(verified,dict) or verified.get('status') is not True or not isinstance(data,dict):raise DomainError('billing_recovery_unavailable','A discovered payment could not be verified.',503)
        if not matches_plan(data,quote):continue
        created=date(data.get('created_at') or data.get('createdAt'))
        customer=data.get('customer') or {}
        if not created or created<intent['created_at'] or created>account['scan_until'] or not isinstance(customer,dict) or customer.get('customer_code')!=account['customer_code'] or number(customer.get('id'))!=account['customer_id']:raise DomainError('billing_recovery_mismatch','A provider payment needs review before access can change.',409)
        apply_charge(uid,quote,reference,data)
    with transaction() as c:
        # A concurrent plan change invalidates the old scan instead of advancing its cursor.
        query(c,'UPDATE platform_accounts SET scan_page=:page,scan_until=:until WHERE user_id=:uid AND quote_id=:quote AND scan_page=:previous AND scan_until=:previous_until',uid=uid,quote=quote['id'],previous=account['scan_page'],previous_until=account['scan_until'],page=account['scan_page']+1 if len(items)==5 else 1,until=account['scan_until'] if len(items)==5 else None)


def process_due(limit=5):
    completed=0
    with transaction() as c:
        pending=rows(c,"SELECT id FROM platform_checkouts WHERE state IN('initializing','pending','unknown') AND next_check_at<=now() ORDER BY next_check_at LIMIT :limit",limit=max(1,min(100,limit)))
    for row in pending:
        reconcile_checkout(row['id']);completed+=1
    with transaction() as c:events=rows(c,"SELECT body_hash FROM platform_billing_inbox WHERE status='queued' AND next_attempt_at<=now() ORDER BY next_attempt_at,received_at LIMIT :limit",limit=max(1,min(100,limit)))
    for candidate in events:
        with transaction() as c:row=one(c,"UPDATE platform_billing_inbox SET attempts=attempts+1,next_attempt_at=now()+interval '2 minutes' WHERE body_hash=:hash AND status='queued' AND next_attempt_at<=now() RETURNING *",hash=candidate['body_hash'])
        if not row:continue
        try:
            process_event(row)
            with transaction() as c:query(c,"UPDATE platform_billing_inbox SET status='processed',last_error=NULL WHERE body_hash=:hash AND attempts=:attempt",hash=row['body_hash'],attempt=row['attempts'])
            completed+=1
        except Exception as error:
            code=error.code if isinstance(error,DomainError) else type(error).__name__
            with transaction() as c:query(c,"UPDATE platform_billing_inbox SET last_error=:error,next_attempt_at=now()+make_interval(secs=>:delay) WHERE body_hash=:hash AND attempts=:attempt",hash=row['body_hash'],attempt=row['attempts'],error=code[:100],delay=min(3600,30*(2**min(row['attempts'],7))))
    with transaction() as c:accounts=rows(c,'SELECT user_id FROM platform_accounts WHERE next_check_at<=now() ORDER BY next_check_at LIMIT :limit',limit=max(1,min(100,limit)))
    for row in accounts:
        with transaction() as c:
            claimed=one(c,"UPDATE platform_accounts SET next_check_at=now()+interval '5 minutes' WHERE user_id=:uid AND next_check_at<=now() RETURNING user_id",uid=row['user_id'])
        if not claimed:continue
        try:
            sync_account(row['user_id'])
            recover_payments(row['user_id'])
        except Exception as error:
            with transaction() as c:query(c,"UPDATE platform_accounts SET last_error=:error,next_check_at=now()+interval '60 seconds' WHERE user_id=:uid",uid=row['user_id'],error=(error.code if isinstance(error,DomainError) else type(error).__name__)[:100])
        with transaction() as c:
            profile=one(c,'SELECT id,subscription_tier FROM profiles WHERE id=:uid',uid=row['user_id'])
            if profile:
                tier=effective_tier(c,profile)
                if tier!=profile['subscription_tier']:
                    query(c,'UPDATE profiles SET subscription_tier=:tier,updated_at=now() WHERE id=:uid',uid=row['user_id'],tier=tier);audit(c,None,'platform_entitlement_changed',row['user_id'],{'tier':tier})
    return completed

def worker_settings(config):
    values=[]
    for name,default,maximum in [('PLATFORM_BILLING_BATCH_SIZE',5,100),('PLATFORM_BILLING_TICK_SECONDS',30,300)]:
        raw=str(config.get(name,default))
        if not raw.isdigit() or not 1<=int(raw)<=maximum:raise ValueError(name+' is outside supported integer bounds')
        values.append(int(raw))
    return tuple(values)
