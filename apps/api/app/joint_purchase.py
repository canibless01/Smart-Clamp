"""Explicit gifts from ONE new vend; existing room credit/issued allowances are never moved."""
import hashlib
from flask import Blueprint,current_app,g,request,jsonify
from .db import transaction,one,rows,query,device,resident_authority,uuid_string,json_text,audit,DomainError
from .live_auth import authenticated
bp=Blueprint('joint_purchase',__name__)
def enabled():return current_app.config.get('SHARED_PURCHASES_ENABLED')=='true'

def source(c,wid,actor):
    w=one(c,'SELECT * FROM wallets WHERE id=:id',id=uuid_string(wid))
    if not w or not w['device_id']:raise DomainError('not_found','Room wallet not found.',404)
    d=device(c,actor,w['device_id'],write=True)
    if not resident_authority(c,actor,d):raise DomainError('not_found','Room wallet not found.',404)
    room=one(c,'SELECT * FROM rooms WHERE id=:id',id=d['room_id'])
    destination=one(c,'SELECT * FROM building_payment_destinations WHERE building_id=:id',id=room['building_id']) if room else None
    if not destination or d['linked_meter_id']!=destination['linked_meter_id']:raise DomainError('shared_meter_required','Sharing a new purchase requires a reviewed shared-meter destination.',409)
    occupancy=one(c,'SELECT id,tenant_id FROM occupancies WHERE room_id=:id AND end_at IS NULL',id=room['id'])
    return w,d,room,destination,{'room_id':str(room['id']),'device_id':str(d['id']),'beneficiary_id':str(occupancy['tenant_id'] if occupancy else d['owner_id']),'occupancy_id':str(occupancy['id']) if occupancy else None}

def candidates(c,bid,meter):
    return rows(c,"""SELECT w.id AS wallet_id,r.id AS room_id,r.label AS room_label,d.id AS device_id,o.id AS occupancy_id,
      coalesce(o.tenant_id,d.owner_id) AS beneficiary_id
      FROM rooms r JOIN devices d ON d.room_id=r.id JOIN wallets w ON w.device_id=d.id
      LEFT JOIN occupancies o ON o.room_id=r.id AND o.end_at IS NULL
      WHERE r.building_id=:bid AND d.linked_meter_id=:meter AND coalesce(o.tenant_id,d.owner_id) IS NOT NULL
      ORDER BY r.label,w.id LIMIT 51""",bid=bid,meter=meter)

@bp.get('/api/v1/wallets/<wallet_id>/share-options')
@authenticated
def options(wallet_id):
    if not enabled():return jsonify(available=False,items=[])
    with transaction() as c:
        try:w,d,room,destination,snapshot=source(c,wallet_id,g.actor)
        except DomainError as error:
            if error.code=='shared_meter_required':return jsonify(available=False,items=[])
            raise
        items=candidates(c,room['building_id'],destination['linked_meter_id'])
    if len(items)>50:raise DomainError('shared_group_review','This building needs a reviewed larger-group allocation workflow.',409)
    return jsonify(available=True,items=[{'wallet_id':item['wallet_id'],'room_label':item['room_label'],'is_your_room':str(item['wallet_id'])==str(w['id'])} for item in items],qualification='Optional gifts of this new purchase only. Room credit remains independent. Other residents are not charged; no old balance or device allowance is moved.')

def validate_snapshot(c,snapshot,meter):
    d=one(c,'SELECT * FROM devices WHERE id=:id',id=snapshot['device_id'])
    occupant=one(c,'SELECT id,tenant_id FROM occupancies WHERE room_id=:id AND end_at IS NULL',id=snapshot['room_id'])
    beneficiary=occupant['tenant_id'] if occupant else d['owner_id'] if d else None
    if not d or str(d['room_id'])!=str(snapshot['room_id']) or d['linked_meter_id']!=meter or str(beneficiary)!=str(snapshot['beneficiary_id']) or (str(occupant['id']) if occupant else None)!=snapshot['occupancy_id']:raise DomainError('allocation_scope_changed','A room, resident or meter changed. This purchase needs review; credit has not been reassigned.',409)

def validate_recipients(c,q,recipients):
    snapshots=[{key:str(item[key]) if item[key] is not None else None for key in ('room_id','device_id','beneficiary_id','occupancy_id')} for item in recipients]
    room_ids=sorted(set(item['room_id'] for item in snapshots));device_ids=sorted(set(item['device_id'] for item in snapshots))
    locked=rows(c,'SELECT id,building_id FROM rooms WHERE id=ANY(CAST(:ids AS uuid[])) ORDER BY id FOR UPDATE',ids=room_ids)
    plan=one(c,'SELECT building_id FROM joint_purchase_plans WHERE quote_id=:id',id=q['id'])
    destination=one(c,'SELECT linked_meter_id FROM building_payment_destinations WHERE building_id=:id',id=plan['building_id']) if plan else None
    if not plan or not destination or destination['linked_meter_id']!=q['destination_meter_id'] or len(locked)!=len(room_ids) or any(item['building_id']!=plan['building_id'] for item in locked):raise DomainError('allocation_scope_changed','The original building or meter destination changed. Credit remains held.',409)
    rows(c,'SELECT id FROM devices WHERE id=ANY(CAST(:ids AS uuid[])) ORDER BY id FOR UPDATE',ids=device_ids)
    for snapshot in snapshots:validate_snapshot(c,snapshot,q['destination_meter_id'])

def validate_plan(c,q,plan):
    recipients=rows(c,'SELECT r.*,w.device_id FROM joint_purchase_recipients r JOIN wallets w ON w.id=r.wallet_id WHERE r.quote_id=:id ORDER BY r.wallet_id',id=q['id'])
    validate_recipients(c,q,[plan['source_snapshot']]+recipients)
    return recipients

@bp.post('/api/v1/payments/quotes/<quote_id>/allocation')
@authenticated
def freeze(quote_id):
    if not enabled():raise DomainError('shared_purchase_unavailable','Shared purchase allocation is not enabled.',503)
    data=request.get_json() or {};items=data.get('items') if isinstance(data,dict) else None
    if not isinstance(data,dict) or set(data)!={'items','gift_consent'} or data.get('gift_consent') is not True or not isinstance(items,list) or not 2<=len(items)<=50:raise DomainError('allocation_consent_required','Choose at least two rooms and explicitly confirm this purchase is a gift, not a charge to another resident.')
    normalized=[]
    for item in items:
        if not isinstance(item,dict) or set(item)!={'wallet_id','share_bps'} or type(item['share_bps']) is not int or not 1<=item['share_bps']<=10000:raise DomainError('invalid_allocation','Each selected room needs a positive share.')
        normalized.append({'wallet_id':uuid_string(item['wallet_id']),'share_bps':item['share_bps']})
    normalized.sort(key=lambda item:item['wallet_id'])
    if len({item['wallet_id'] for item in normalized})!=len(normalized) or sum(item['share_bps'] for item in normalized)!=10000:raise DomainError('invalid_allocation','Choose each room once; shares must total exactly 100%.')
    digest=hashlib.sha256(json_text(normalized).encode()).hexdigest();qid=uuid_string(quote_id)
    with transaction() as c:
        query(c,'SELECT pg_advisory_xact_lock(hashtextextended(:key,0))',key='checkout:'+qid)
        q=one(c,'SELECT * FROM quotes WHERE id=:id AND expires_at>now()',id=qid)
        if not q:raise DomainError('quote_expired','Review a new purchase quote.',409)
        w,d,room,destination,snapshot=source(c,q['wallet_id'],g.actor)
        previous=one(c,'SELECT * FROM joint_purchase_plans WHERE quote_id=:id',id=qid)
        if previous:
            if str(previous['payer_id'])!=str(g.actor['id']) or previous['content_hash']!=digest:raise DomainError('allocation_frozen','This quote already has an agreed allocation. Review a new quote to change it.',409)
            return jsonify(status='agreed',quote_id=qid)
        if one(c,'SELECT id FROM payments WHERE quote_id=:id',id=qid):raise DomainError('checkout_already_started','Allocation must be agreed before checkout starts.',409)
        choices={str(item['wallet_id']):item for item in candidates(c,room['building_id'],destination['linked_meter_id'])}
        if any(item['wallet_id'] not in choices for item in normalized) or q['destination_meter_id']!=destination['linked_meter_id']:raise DomainError('invalid_allocation','Select rooms using this same reviewed shared meter.')
        query(c,'INSERT INTO joint_purchase_plans(quote_id,payer_id,building_id,source_snapshot,content_hash) VALUES(:quote,:uid,:bid,CAST(:snapshot AS jsonb),:hash)',quote=qid,uid=g.actor['id'],bid=room['building_id'],snapshot=json_text(snapshot),hash=digest)
        for item in normalized:
            choice=choices[item['wallet_id']]
            query(c,'INSERT INTO joint_purchase_recipients(quote_id,wallet_id,beneficiary_id,room_id,occupancy_id,room_label,share_bps) VALUES(:quote,:wallet,:uid,:room,:occupancy,:label,:share)',quote=qid,wallet=item['wallet_id'],uid=choice['beneficiary_id'],room=choice['room_id'],occupancy=choice['occupancy_id'],label=choice['room_label'],share=item['share_bps'])
        plan=one(c,'SELECT * FROM joint_purchase_plans WHERE quote_id=:id',id=qid);validate_plan(c,q,plan)
        audit(c,g.actor['id'],'joint_purchase_gift_agreed',qid,{'content_hash':digest,'room_count':len(normalized),'other_residents_charged':False})
    return jsonify(status='agreed',quote_id=qid),201

def checkout_guard(c,q,actor):
    plan=one(c,'SELECT * FROM joint_purchase_plans WHERE quote_id=:id',id=q['id'])
    if plan:
        if not enabled():raise DomainError('shared_purchase_unavailable','New shared-purchase checkouts are paused. Existing payments remain eligible for reconciliation.',503)
        if str(plan['payer_id'])!=str(actor['id']):raise DomainError('not_found','Purchase quote not found.',404)
        validate_plan(c,q,plan)

def divide(total,recipients):
    amounts=[total*item['share_bps']//10000 for item in recipients]
    order=sorted(range(len(recipients)),key=lambda i:(-(total*recipients[i]['share_bps']%10000),str(recipients[i]['wallet_id'])))
    for index in order[:total-sum(amounts)]:amounts[index]+=1
    return amounts

def release(c,p,q,actual,source_name,resolution=None):
    plan=one(c,'SELECT * FROM joint_purchase_plans WHERE quote_id=:id',id=q['id'])
    if not plan:return False
    review=one(c,'SELECT id,status,current_proposal_id FROM joint_allocation_reviews WHERE payment_id=:id',id=p['id'])
    if resolution is None:
        if review:raise DomainError('allocation_review_required','Open Billing allocation reviews to resolve this held purchase. Credit has not been reassigned.',409)
        recipients=validate_plan(c,q,plan)
    else:
        if not review or review['status']!='ready' or review['current_proposal_id']!=resolution['id']:raise DomainError('consent_required','The current allocation review must be ready for release.',409)
        recipients=resolution['recipients'];validate_recipients(c,q,recipients)
    ids=sorted(set([str(q['wallet_id'])]+[str(item['wallet_id']) for item in recipients]))
    wallets={str(w['id']):w for w in rows(c,'SELECT * FROM wallets WHERE id=ANY(CAST(:ids AS uuid[])) ORDER BY id FOR UPDATE',ids=ids)}
    source_wallet=wallets[str(q['wallet_id'])]
    if source_wallet['reserved_mwh']<p['units_mwh'] or source_wallet['reserved_kobo']<q['wallet_value_kobo']:raise DomainError('reservation_mismatch','The purchase reservation needs review.',409)
    units=divide(actual,recipients);values=divide(q['wallet_value_kobo'],recipients)
    if resolution and any(item['units_mwh']!=energy or item['value_kobo']!=value for item,energy,value in zip(recipients,units,values)):raise DomainError('allocation_amount_changed','The verified amounts changed. A new proposal and fresh agreements are required.',409)
    if any(value<=0 for value in units):raise DomainError('allocation_too_small','Delivered units cannot cover every agreed share. The purchase needs review.',409)
    query(c,'UPDATE wallets SET reserved_mwh=reserved_mwh-:units,reserved_kobo=reserved_kobo-:cash,ledger_version=ledger_version+1,updated_at=now() WHERE id=:id',id=source_wallet['id'],units=p['units_mwh'],cash=q['wallet_value_kobo'])
    tx=one(c,"INSERT INTO ledger_transactions(wallet_id,kind,provider_reference,created_by) VALUES(:wallet,'recharge',:ref,:uid) RETURNING id",wallet=source_wallet['id'],ref='joint-reservation:'+str(p['id']),uid=p['payer_id'])
    for account,direction in [('reserved_customer_liability','debit'),('joint_purchase_clearing','credit')]:query(c,'INSERT INTO ledger_entries(transaction_id,wallet_id,account,direction,amount_kobo) VALUES(:tx,:wallet,:account,:direction,:value)',tx=tx['id'],wallet=source_wallet['id'],account=account,direction=direction,value=q['wallet_value_kobo'])
    from .work import notify
    for item,energy,value in zip(recipients,units,values):
        w=wallets[str(item['wallet_id'])]
        tx=one(c,"INSERT INTO ledger_transactions(wallet_id,kind,provider_reference,created_by) VALUES(:wallet,'recharge',:ref,:uid) RETURNING id",wallet=w['id'],ref='joint-credit:'+str(p['id'])+':'+str(w['id']),uid=p['payer_id'])
        for account,direction in [('vended_energy','debit'),('customer_available_energy','credit')]:query(c,'INSERT INTO ledger_entries(transaction_id,wallet_id,account,direction,energy_mwh) VALUES(:tx,:wallet,:account,:direction,:value)',tx=tx['id'],wallet=w['id'],account=account,direction=direction,value=energy)
        if value:
            for account,direction in [('joint_purchase_clearing','debit'),('available_customer_liability','credit')]:query(c,'INSERT INTO ledger_entries(transaction_id,wallet_id,account,direction,amount_kobo) VALUES(:tx,:wallet,:account,:direction,:value)',tx=tx['id'],wallet=w['id'],account=account,direction=direction,value=value)
        query(c,'UPDATE wallets SET available_mwh=available_mwh+:energy,available_kobo=available_kobo+:value,ledger_version=ledger_version+1,updated_at=now() WHERE id=:id',id=w['id'],energy=energy,value=value)
        query(c,'INSERT INTO energy_credit_lots(wallet_id,payment_id,credited_mwh,cost_kobo,remaining_mwh,remaining_cost_kobo) VALUES(:wallet,:pid,:energy,:value,:energy,:value)',wallet=w['id'],pid=p['id'],energy=energy,value=value)
        query(c,'INSERT INTO joint_purchase_receipts(payment_id,wallet_id,beneficiary_id,room_label,units_mwh,value_kobo,source,resolution_id) VALUES(:pid,:wallet,:uid,:label,:energy,:value,:source,:resolution)',pid=p['id'],wallet=w['id'],uid=item['beneficiary_id'],label=item['room_label'],energy=energy,value=value,source=source_name,resolution=resolution['id'] if resolution else None)
        query(c,"UPDATE off_reasons SET active=false WHERE device_id=:id AND reason='wallet_zero'",id=w['device_id'])
        notify(c,item['beneficiary_id'],'payment.shared_credit','Your agreed share of a new electricity purchase is available. Other device restrictions may still apply.','joint-credit:'+str(p['id'])+':'+str(w['id']),channels=[],details={'device_id':str(w['device_id']),'wallet_id':str(w['id'])})
    query(c,"UPDATE payments SET credit_state='available',vending_state='confirmed',credited_at=now(),version=version+1,updated_at=now() WHERE id=:id",id=p['id'])
    audit(c,p['payer_id'],'joint_purchase_released',p['id'],{'delivered_units_mwh':actual,'value_kobo':q['wallet_value_kobo'],'beneficiaries':len(recipients),'source':source_name})
    return True

@bp.get('/api/v1/users/me/shared-purchase-receipts')
@authenticated
def receipts():
    with transaction() as c:
        items=rows(c,'SELECT payment_id,wallet_id,room_label,units_mwh,value_kobo,source,resolution_id,created_at FROM joint_purchase_receipts WHERE beneficiary_id=:uid ORDER BY created_at DESC,payment_id,wallet_id LIMIT 101',uid=g.actor['id'])
    return jsonify(items=items[:100],more_available=len(items)>100,qualification='Your own credited shares only; other residents’ balances and payment tokens are private.')
