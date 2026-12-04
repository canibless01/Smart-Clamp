"""Consented resolution of an UNRELEASED, actually vended shared purchase; no refunds or old allowance transfers."""
from flask import Blueprint,g,request,jsonify
from .db import transaction,one,rows,query,scalar,uuid_string,json_text,audit,DomainError
from .live_auth import authenticated,staff
from .joint_purchase import candidates,divide,validate_recipients
bp=Blueprint('joint_review',__name__)
REVIEWERS=('internal_finance','internal_superadmin')
HOLD_CODES={'allocation_scope_changed','allocation_too_small','reservation_mismatch','allocation_review_required'}
def is_reviewer():return g.actor['role'] in REVIEWERS

def body():
    data=request.get_json() or {}
    if not isinstance(data,dict):raise DomainError('validation_error','A request object is required.')
    return data

def record_hold(pid,uid,reason):
    if reason not in HOLD_CODES:return
    with transaction() as c:
        p=one(c,"SELECT p.* FROM payments p JOIN joint_purchase_plans j ON j.quote_id=p.quote_id WHERE p.id=:id AND p.payer_id=:uid AND p.payment_state='verified' AND p.credit_state='reserved' AND p.delivered_units_mwh IS NOT NULL FOR UPDATE OF p",id=pid,uid=uid)
        if not p:return
        case=one(c,'INSERT INTO joint_allocation_reviews(payment_id,reason,meter_entry_attested_at) VALUES(:pid,:reason,now()) ON CONFLICT(payment_id) DO NOTHING RETURNING id',pid=pid,reason=reason)
        if case:
            query(c,"INSERT INTO joint_resolution_events(review_id,actor_id,action,note) VALUES(:id,:uid,'held','Payer attested meter entry; allocation could not safely be released.')",id=case['id'],uid=uid)
            audit(c,uid,'joint_allocation_held',case['id'],{'payment_id':str(pid),'reason':reason,'physical_meter_reading':False})
            from .work import notify
            notify(c,uid,'payment.allocation_review','Your new shared-purchase allocation needs review. Your meter-entry confirmation was recorded; no room credit has been reassigned. Open Billing allocation reviews.','joint-review:'+str(case['id']),channels=[])

def access(c,rid,lock=False):
    case=one(c,'SELECT r.*,p.payer_id,p.quote_id,p.delivered_units_mwh,p.credit_state,p.payment_state,q.wallet_value_kobo,q.destination_meter_id,j.building_id FROM joint_allocation_reviews r JOIN payments p ON p.id=r.payment_id JOIN quotes q ON q.id=p.quote_id JOIN joint_purchase_plans j ON j.quote_id=q.id WHERE r.id=:id'+(' FOR UPDATE OF r' if lock else ''),id=uuid_string(rid))
    if not case:raise DomainError('not_found','Allocation review not found.',404)
    own=str(case['payer_id'])==str(g.actor['id']) or one(c,'SELECT 1 FROM joint_purchase_recipients WHERE quote_id=:id AND beneficiary_id=:uid',id=case['quote_id'],uid=g.actor['id']) or one(c,'SELECT 1 FROM joint_resolution_parties u JOIN joint_resolution_proposals p ON p.id=u.proposal_id WHERE p.review_id=:id AND u.user_id=:uid',id=case['id'],uid=g.actor['id'])
    if not own and not is_reviewer():raise DomainError('not_found','Allocation review not found.',404)
    return case

def context(c,case):
    return one(c,'SELECT * FROM quotes WHERE id=:id',id=case['quote_id']),one(c,'SELECT * FROM joint_purchase_plans WHERE quote_id=:id',id=case['quote_id'])

def check_staff(c,case,data):
    staff(*REVIEWERS)
    if type(data.get('version')) is not int or data['version']!=case['version']:raise DomainError('version_conflict','This review changed. Refresh before continuing.',409)
    if str(case['assigned_to'])!=str(g.actor['id']):raise DomainError('review_claim_required','Claim this review before changing it.',409)
    if case['status']=='released' or case['credit_state']=='available':raise DomainError('review_closed','This purchase has already been released.',409)
    if str(case['payer_id'])==str(g.actor['id']) or one(c,'SELECT 1 FROM joint_purchase_recipients WHERE quote_id=:id AND beneficiary_id=:uid',id=case['quote_id'],uid=g.actor['id']) or one(c,'SELECT 1 FROM joint_resolution_parties u JOIN joint_resolution_proposals p ON p.id=u.proposal_id WHERE p.review_id=:id AND u.user_id=:uid',id=case['id'],uid=g.actor['id']):raise DomainError('independent_reviewer_required','A different finance reviewer must handle a purchase in which you participate.',403)

def event(c,case,action,note):
    query(c,'INSERT INTO joint_resolution_events(review_id,actor_id,action,note) VALUES(:id,:uid,:action,:note)',id=case['id'],uid=g.actor['id'],action=action,note=note)
    audit(c,g.actor['id'],'joint_resolution_'+action,case['id'])

@bp.get('/api/v1/billing/allocation-reviews')
@authenticated
def listing():
    before=request.args.get('before')
    if set(request.args)-{'before'} or len(request.args.getlist('before'))>1:raise DomainError('invalid_cursor','Use the review history links to load older records.')
    with transaction() as c:
        pivot=access(c,before) if before else None
        bounds=' AND (r.created_at,r.id)<(:at,:before)' if pivot else ''
        items=rows(c,"""SELECT r.id,r.payment_id,r.status,r.reason,r.version,r.created_at,r.assigned_to
          FROM joint_allocation_reviews r JOIN payments p ON p.id=r.payment_id
          WHERE (:reviewer OR p.payer_id=:uid OR EXISTS(SELECT 1 FROM joint_purchase_recipients a WHERE a.quote_id=p.quote_id AND a.beneficiary_id=:uid)
          OR EXISTS(SELECT 1 FROM joint_resolution_parties u JOIN joint_resolution_proposals v ON v.id=u.proposal_id WHERE v.review_id=r.id AND u.user_id=:uid))"""+bounds+" ORDER BY r.created_at DESC,r.id DESC LIMIT 101",reviewer=is_reviewer(),uid=g.actor['id'],at=pivot['created_at'] if pivot else None,before=pivot['id'] if pivot else None)
    return jsonify(items=items[:100],next_cursor=str(items[99]['id']) if len(items)>100 else None,more_available=len(items)>100,can_review=is_reviewer())

@bp.get('/api/v1/billing/allocation-reviews/<review_id>')
@authenticated
def detail(review_id):
    with transaction() as c:
        case=access(c,review_id);proposal=one(c,'SELECT * FROM joint_resolution_proposals WHERE id=:id',id=case['current_proposal_id']) if case['current_proposal_id'] else None
        originals=rows(c,'SELECT * FROM joint_purchase_recipients WHERE quote_id=:id ORDER BY wallet_id',id=case['quote_id'])
        original_units=divide(case['delivered_units_mwh'],originals);original_values=divide(case['wallet_value_kobo'],originals)
        own_original=[{'room_label':item['room_label'],'units_mwh':energy,'value_kobo':value} for item,energy,value in zip(originals,original_units,original_values) if str(item['beneficiary_id'])==str(g.actor['id'])]
        consent=one(c,'SELECT accepted FROM joint_resolution_consents WHERE proposal_id=:pid AND user_id=:uid',pid=proposal['id'],uid=g.actor['id']) if proposal else None
        party=bool(proposal and one(c,'SELECT 1 FROM joint_resolution_parties WHERE proposal_id=:pid AND user_id=:uid',pid=proposal['id'],uid=g.actor['id']))
        result={key:case[key] for key in ('id','payment_id','status','reason','version','created_at','meter_entry_attested_at') if key in case}
        result.update(can_review=is_reviewer(),assigned_to_me=str(case['assigned_to'])==str(g.actor['id']),can_claim=is_reviewer() and case['assigned_to'] is None,own_original_shares=own_original,proposal_id=proposal['id'] if proposal else None,party_note=proposal['party_note'] if proposal else None,can_consent=party and consent is None and case['status']=='proposed',consent=consent['accepted'] if consent else None,own_proposed_shares=[item for item in proposal['recipients'] if item['beneficiary_id']==str(g.actor['id'])] if proposal else [])
        if is_reviewer() or str(case['payer_id'])==str(g.actor['id']):result.update(actual_units_mwh=case['delivered_units_mwh'],electricity_value_kobo=case['wallet_value_kobo'])
        if is_reviewer():
            from .case_assignment import responders
            result.update(can_assign=g.actor['role']=='internal_superadmin',responders=responders(c,REVIEWERS))
            choices=candidates(c,case['building_id'],case['destination_meter_id']);result.update(choices=[{'wallet_id':item['wallet_id'],'room_label':item['room_label']} for item in choices[:50]],proposed_shares=proposal['recipients'] if proposal else [],consent_counts=dict(one(c,'SELECT count(*) AS required,count(s.user_id) FILTER(WHERE s.accepted) AS accepted FROM joint_resolution_parties p LEFT JOIN joint_resolution_consents s USING(proposal_id,user_id) WHERE p.proposal_id=:id',id=proposal['id'])) if proposal else None)
    return jsonify(result)

@bp.post('/api/v1/billing/allocation-reviews/<review_id>/claim')
@authenticated
def claim(review_id):
    staff(*REVIEWERS);data=body()
    with transaction() as c:
        case=access(c,review_id,True)
        if data.get('version')!=case['version'] or type(data.get('version')) is not int:raise DomainError('version_conflict','Refresh this review before claiming it.',409)
        if case['assigned_to'] and str(case['assigned_to'])!=str(g.actor['id']):raise DomainError('already_assigned','Another reviewer owns this case.',409)
        updated=dict(case);updated['assigned_to']=g.actor['id'];check_staff(c,updated,data)
        query(c,'UPDATE joint_allocation_reviews SET assigned_to=:uid,version=version+1,updated_at=now() WHERE id=:id',uid=g.actor['id'],id=case['id']);event(c,case,'claimed','Finance reviewer claimed this held purchase.')
    return jsonify(status='claimed')

@bp.post('/api/v1/billing/allocation-reviews/<review_id>/assignment')
@authenticated
def assignment(review_id):
    staff(*REVIEWERS);data=body()
    from .case_assignment import change
    if data.get('action') not in ('release','assign'):raise DomainError('validation_error','Choose release or assign.')
    with transaction() as c:
        case=access(c,review_id,True)
        if type(data.get('version')) is not int or data['version']!=case['version']:raise DomainError('version_conflict','Refresh this review before changing assignment.',409)
        if case['status']=='released':raise DomainError('review_closed','This purchase has already been released.',409)
        assignee=change(c,data['action'],case['assigned_to'],data.get('assignee_id'),REVIEWERS)
        query(c,'UPDATE joint_allocation_reviews SET assigned_to=:uid,version=version+1,updated_at=now() WHERE id=:id',id=case['id'],uid=assignee);event(c,case,'assignment_changed','Reviewer assignment changed; financial consent and credit are unchanged.')
    return jsonify(status='assignment_updated')

@bp.post('/api/v1/billing/allocation-reviews/<review_id>/proposal')
@authenticated
def propose(review_id):
    data=body();items=data.get('items');note=data.get('party_note')
    if not isinstance(items,list) or not 1<=len(items)<=50 or not isinstance(note,str) or not 10<=len(note.strip())<=1000:raise DomainError('validation_error','Choose current rooms and provide a clear participant explanation (10–1000 characters).')
    with transaction() as c:
        case=access(c,review_id,True);check_staff(c,case,data)
        choices={str(item['wallet_id']):item for item in candidates(c,case['building_id'],case['destination_meter_id'])};selected=[]
        for item in items:
            if not isinstance(item,dict) or set(item)!={'wallet_id','share_bps'} or type(item.get('share_bps')) is not int or not 1<=item['share_bps']<=10000:raise DomainError('invalid_allocation','Use positive exact percentage shares.')
            chosen=choices.get(uuid_string(item['wallet_id']))
            if not chosen:raise DomainError('allocation_scope_changed','Select current rooms on the original meter.',409)
            if str(chosen['beneficiary_id'])==str(g.actor['id']):raise DomainError('independent_reviewer_required','Another reviewer must propose a share for your own account.',403)
            selected.append({**chosen,'share_bps':item['share_bps']})
        selected.sort(key=lambda item:str(item['wallet_id']))
        if len({str(item['wallet_id']) for item in selected})!=len(selected) or sum(item['share_bps'] for item in selected)!=10000:raise DomainError('invalid_allocation','Shares must total exactly 100% with each room selected once.')
        q,plan=context(c,case);validate_recipients(c,q,selected)
        energy=divide(case['delivered_units_mwh'],selected);cash=divide(case['wallet_value_kobo'],selected)
        if min(energy)<=0:raise DomainError('allocation_too_small','Actual units do not cover these shares.',409)
        frozen=[{**{key:str(item[key]) if item[key] is not None else None for key in ('wallet_id','room_id','device_id','beneficiary_id','occupancy_id')},'room_label':item['room_label'],'share_bps':item['share_bps'],'units_mwh':units,'value_kobo':value} for item,units,value in zip(selected,energy,cash)]
        proposal=one(c,'INSERT INTO joint_resolution_proposals(review_id,version,recipients,party_note,created_by) VALUES(:id,:version,CAST(:items AS jsonb),:note,:uid) RETURNING id',id=case['id'],version=case['version']+1,items=json_text(frozen),note=note.strip(),uid=g.actor['id'])
        parties={str(case['payer_id'])}|{item['beneficiary_id'] for item in frozen}|{str(item['beneficiary_id']) for item in rows(c,'SELECT beneficiary_id FROM joint_purchase_recipients WHERE quote_id=:id',id=case['quote_id'])}|{str(item['user_id']) for item in rows(c,'SELECT u.user_id FROM joint_resolution_parties u JOIN joint_resolution_proposals p ON p.id=u.proposal_id WHERE p.review_id=:id',id=case['id'])}
        for uid in sorted(parties):
            query(c,'INSERT INTO joint_resolution_parties(proposal_id,user_id) VALUES(:id,:uid)',id=proposal['id'],uid=uid)
            from .work import notify
            notify(c,uid,'payment.allocation_proposal','A held-purchase allocation needs your own agreement. Review your proposed share in Billing allocation reviews. No credit has moved.','joint-proposal:'+str(proposal['id'])+':'+uid,channels=[])
        query(c,"UPDATE joint_allocation_reviews SET current_proposal_id=:proposal,status='proposed',version=version+1,updated_at=now() WHERE id=:id",id=case['id'],proposal=proposal['id']);event(c,case,'proposed','A new immutable proposal requires fresh agreement from every affected account.')
    return jsonify(proposal_id=proposal['id']),201

@bp.post('/api/v1/billing/allocation-reviews/<review_id>/consent')
@authenticated
def consent(review_id):
    data=body()
    if type(data.get('accepted')) is not bool:raise DomainError('validation_error','Explicitly accept or decline this allocation proposal.')
    with transaction() as c:
        case=access(c,review_id,True);pid=uuid_string(data.get('proposal_id'))
        if str(case['current_proposal_id'])!=pid:raise DomainError('proposal_changed','This proposal changed. Review the current amounts.',409)
        if not one(c,'SELECT 1 FROM joint_resolution_parties WHERE proposal_id=:id AND user_id=:uid',id=pid,uid=g.actor['id']):raise DomainError('not_found','Your allocation proposal was not found.',404)
        old=one(c,'SELECT accepted FROM joint_resolution_consents WHERE proposal_id=:id AND user_id=:uid',id=pid,uid=g.actor['id'])
        if old:
            if old['accepted']!=data['accepted']:raise DomainError('consent_recorded','Your decision is recorded. Ask for a fresh proposal to change it.',409)
            return jsonify(status='recorded')
        if case['status']!='proposed':raise DomainError('proposal_closed','This proposal is no longer accepting decisions.',409)
        query(c,'INSERT INTO joint_resolution_consents(proposal_id,user_id,accepted) VALUES(:id,:uid,:accepted)',id=pid,uid=g.actor['id'],accepted=data['accepted'])
        remaining=scalar(c,'SELECT count(*) FROM joint_resolution_parties u LEFT JOIN joint_resolution_consents s USING(proposal_id,user_id) WHERE u.proposal_id=:id AND s.user_id IS NULL',id=pid)
        status='declined' if not data['accepted'] else 'ready' if remaining==0 else 'proposed'
        query(c,'UPDATE joint_allocation_reviews SET status=:status,version=version+1,updated_at=now() WHERE id=:id',id=case['id'],status=status);event(c,case,'consented' if data['accepted'] else 'declined','Own-account proposal decision recorded.')
    return jsonify(status=status)

@bp.post('/api/v1/billing/allocation-reviews/<review_id>/release')
@authenticated
def release(review_id):
    data=body()
    with transaction() as c:
        case=access(c,review_id,True);check_staff(c,case,data)
        if case['status']!='ready' or str(case['current_proposal_id'])!=uuid_string(data.get('proposal_id')):raise DomainError('consent_required','All affected accounts must agree to the current proposal before release.',409)
        if scalar(c,'SELECT count(*) FROM joint_resolution_parties u LEFT JOIN joint_resolution_consents s USING(proposal_id,user_id) WHERE u.proposal_id=:id AND s.accepted IS DISTINCT FROM true',id=case['current_proposal_id']):raise DomainError('consent_required','Every affected account must agree.',409)
        if data.get('review_confirmed') is not True:raise DomainError('review_confirmation_required','Explicitly confirm that you reviewed the verified delivery and all required agreements.')
        p=one(c,'SELECT * FROM payments WHERE id=:id FOR UPDATE',id=case['payment_id'])
        if p['payment_state']!='verified' or p['credit_state']!='reserved' or p['vending_state']!='token_pending_entry':raise DomainError('payment_review_required','The payment or delivery state changed; credit has not been released.',409)
        proposal=one(c,'SELECT * FROM joint_resolution_proposals WHERE id=:id',id=case['current_proposal_id']);q,plan=context(c,case)
        from .joint_purchase import release as release_credit
        release_credit(c,p,q,p['delivered_units_mwh'],'payer_meter_entry_attestation_after_consented_review',resolution=proposal)
        query(c,"UPDATE joint_allocation_reviews SET status='released',version=version+1,updated_at=now() WHERE id=:id",id=case['id']);event(c,case,'released','Verified new-vend credit released according to the unanimously agreed current proposal.')
        from .work import notify
        for party in rows(c,'SELECT user_id FROM joint_resolution_parties WHERE proposal_id=:id',id=proposal['id']):notify(c,party['user_id'],'payment.allocation_resolved','The agreed held-purchase allocation has been released. Open Billing allocation reviews for the recorded outcome.','joint-resolved:'+str(proposal['id'])+':'+str(party['user_id']),channels=[])
    return jsonify(status='released')
