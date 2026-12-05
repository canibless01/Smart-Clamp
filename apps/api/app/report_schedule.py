"""Opted-in private monthly summaries, issued from recorded measurements only."""
import base64,hashlib,json,secrets,uuid
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from flask import Blueprint,current_app,g,request,jsonify
from .db import transaction,one,rows,query,device,audit,json_text,DomainError
from .live_auth import authenticated
from .idempotency import idempotent
from .protocol import canonical
from .reports import signer
bp=Blueprint('report_schedule',__name__)
LAGOS=ZoneInfo('Africa/Lagos')

def next_month(at):
    local=at.astimezone(LAGOS)
    return datetime(local.year+(local.month==12),1 if local.month==12 else local.month+1,1,tzinfo=LAGOS).astimezone(timezone.utc)

def scope(c,dev):
    occupancy=one(c,'SELECT id,tenant_id,start_at FROM occupancies WHERE room_id=:room AND end_at IS NULL',room=dev['room_id'])
    return {'owner':str(dev['owner_id']) if dev['owner_id'] else None,'room':str(dev['room_id']) if dev['room_id'] else None,'building':str(dev['building_id']) if dev['building_id'] else None,'occupancy':str(occupancy['id']) if occupancy else None}

def public(row,uid):
    if not row or str(row['recipient_id'])!=str(uid):return {'enabled':False,'version':row['version'] if row else 0,'period_start':None,'next_period_end':None,'last_report_id':None,'last_completed_at':None,'last_error':None}
    return {**{key:row[key] for key in ('enabled','version','period_start','last_report_id','last_completed_at','last_error')},'next_period_end':next_month(row['period_start'])}

@bp.route('/api/v1/devices/<device_id>/report-schedule',methods=['GET','POST'])
@authenticated
@idempotent
def schedule(device_id):
    if request.args:raise DomainError('validation_error','Report schedules do not accept query filters.')
    with transaction() as c:
        dev=device(c,g.actor,device_id,write=True)
        if request.method=='POST':
            query(c,'SELECT id FROM devices WHERE id=:id FOR UPDATE',id=dev['id']);dev=device(c,g.actor,device_id,write=True)
        row=one(c,'SELECT * FROM device_report_schedules WHERE device_id=:id',id=dev['id'])
        if request.method=='POST':
            data=request.get_json() or {}
            if set(data)!={'enabled','expected_version'} or type(data['enabled']) is not bool or type(data['expected_version']) is not int:raise DomainError('validation_error','Confirm monthly summaries on or off with the current version.')
            if data['expected_version']!=(row['version'] if row else 0):raise DomainError('stale_schedule','Refresh this schedule before changing it.',409)
            # Start at explicit opt-in; the first month is partial, then full calendar months.
            now=datetime.now(timezone.utc);reset=not row or str(row['recipient_id'])!=g.actor['id'] or data['enabled'] and not row['enabled']
            start=now if reset or not row else row['period_start'];due=next_month(start)
            row=one(c,"""INSERT INTO device_report_schedules(device_id,recipient_id,enabled,version,scope,enabled_since,period_start,next_check_at)
              VALUES(:id,:uid,:enabled,1,CAST(:scope AS jsonb),:now,:start,:due)
              ON CONFLICT(device_id) DO UPDATE SET recipient_id=excluded.recipient_id,enabled=excluded.enabled,version=device_report_schedules.version+1,
              scope=excluded.scope,enabled_since=CASE WHEN :reset THEN excluded.enabled_since ELSE device_report_schedules.enabled_since END,
              period_start=excluded.period_start,next_check_at=excluded.next_check_at,last_error=NULL,updated_at=now(),
              last_report_id=CASE WHEN :reset THEN NULL ELSE device_report_schedules.last_report_id END,
              last_completed_at=CASE WHEN :reset THEN NULL ELSE device_report_schedules.last_completed_at END RETURNING *""",id=dev['id'],uid=g.actor['id'],enabled=data['enabled'],scope=json_text(scope(c,dev)),now=now,start=start,due=due,reset=reset)
            audit(c,g.actor['id'],'report_schedule_changed',dev['id'],{'enabled':row['enabled'],'version':row['version'],'first_period_start':start.isoformat()})
    return jsonify(schedule=public(row,g.actor['id']),qualification='First report covers only time after opt-in until Lagos month-end; later reports cover calendar months. Saved opt-in is not proof the worker ran. Summaries are private; optional delivery follows your separate channel preferences.')

def issue_summary(c,actor,dev,start,end):
    # Recheck historical residence, not just who occupies the room today.
    overlap=one(c,"""SELECT id,tenant_id,start_at,end_at FROM occupancies WHERE room_id=:room AND start_at<:end AND(end_at IS NULL OR end_at>:start)
       AND(tenant_id<>:uid OR start_at>:start OR(end_at IS NOT NULL AND end_at<:end)) LIMIT 1""",room=dev['room_id'],uid=actor['id'],start=start,end=end)
    if overlap:raise DomainError('report_resident_scope','This month includes another or incomplete residency. Re-enable for a new complete month.',403)
    start_ms=int(start.timestamp()*1000);end_ms=int(end.timestamp()*1000)
    eligible="u.accounting_quality='measured' AND r.quality='valid' AND r.clock_quality='trusted' AND u.interval_start_ms>=:start AND u.interval_start_ms<r.occurred_at_ms"
    result=one(c,f"""WITH source AS (
       SELECT r.id,r.occurred_at_ms,r.quality,r.clock_quality,r.voltage_mv,r.real_power_mw,
              u.interval_start_ms,u.consumed_mwh,({eligible}) AS eligible
       FROM readings r LEFT JOIN usage_postings u ON u.reading_id=r.id
       WHERE r.device_id=:id AND r.occurred_at_ms>=:start AND r.occurred_at_ms<:end
    ), intervals AS (
       SELECT *,max(occurred_at_ms) OVER(ORDER BY interval_start_ms,occurred_at_ms,id
           ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_end
       FROM source WHERE eligible
    ), totals AS (
       SELECT count(*) AS eligible,sum(consumed_mwh) AS energy,
              sum(occurred_at_ms-interval_start_ms) AS covered,
              coalesce(bool_or(interval_start_ms<prior_end),false) AS overlapping FROM intervals
    ), observed AS (
       SELECT count(*) AS observations,
              min(voltage_mv) FILTER(WHERE quality='valid' AND clock_quality='trusted') AS min_voltage_mv,
              max(voltage_mv) FILTER(WHERE quality='valid' AND clock_quality='trusted') AS max_voltage_mv,
              max(real_power_mw) FILTER(WHERE quality='valid' AND clock_quality='trusted') AS max_power_mw FROM source
    ) SELECT * FROM totals CROSS JOIN observed""",id=dev['id'],start=start_ms,end=end_ms)
    from .report_intervals import aggregate_fields
    aggregate=aggregate_fields(result['eligible'],result['energy'],result['covered'],result['overlapping'],end_ms-start_ms)
    key,public_key,key_id=signer();rid=str(uuid.uuid4());issued=datetime.now(timezone.utc)
    coverage={'counter_interval_ms':aggregate['counter_interval_ms'],'requested_period_ms':end_ms-start_ms,'eligible_intervals':result['eligible'],'observation_count':result['observations']}
    snapshot={'schema_version':2,'environment':'isolated_qa' if current_app.testing is True else 'configured','report_id':rid,'issued_at':issued.isoformat(),'device_id':str(dev['id']),
       'period_start':start.isoformat(),'period_end':end.isoformat(),'period_kind':'calendar_month' if start.astimezone(LAGOS).day==1 and start.astimezone(LAGOS).time().isoformat()=='00:00:00' else 'partial_month_after_opt_in','display_timezone':'Africa/Lagos','issuance_mode':'monthly_schedule','summary_kind':'measured_interval_aggregate',
       'coverage':coverage,'measured_consumption_mwh':aggregate['measured_consumption_mwh'],'consumption_status':aggregate['consumption_status'],
       'readings':[],'extrema':{name:result[name] for name in ('min_voltage_mv','max_voltage_mv','max_power_mw')},
       'limitations':['This signed summary contains aggregates, not every individual observation. Exact records remain in authorised measurement history.',
         'Missing or boundary-crossing intervals remain unknown; overlapping intervals make the aggregate and its coverage unavailable. Measured consumption is not a complete bill or continuous supply-availability claim.',
         'No theft determination, electrical certification, liability allocation or utility-approved credit is issued. Public sharing is disabled for scheduled summaries.']}
    raw=canonical(json.loads(json_text(snapshot)));digest=hashlib.sha256(raw).hexdigest();signature=base64.b64encode(key.sign(raw,padding.PKCS1v15(),hashes.SHA256())).decode();token=secrets.token_urlsafe(32)
    query(c,"""INSERT INTO reports(id,device_id,subject_type,subject_id,canonical_bytes,sha256,signature,key_id,public_key_pem,public_token_hash,coverage,created_by,period_start,period_end,issued_at,revoked_at)
      VALUES(:id,:device,'device',:device,:raw,:hash,:signature,:key,:public,:token,CAST(:coverage AS jsonb),:uid,:start,:end,:issued,:issued)""",id=rid,device=dev['id'],raw=raw,hash=digest,signature=signature,key=key_id,public=public_key,token=hashlib.sha256(token.encode()).hexdigest(),coverage=json_text(coverage),uid=actor['id'],start=start,end=end,issued=issued)
    query(c,'INSERT INTO scheduled_report_issues(device_id,recipient_id,period_start,period_end,report_id) VALUES(:device,:uid,:start,:end,:report)',device=dev['id'],uid=actor['id'],start=start,end=end,report=rid)
    audit(c,None,'scheduled_report_issued',rid,{'recipient_id':str(actor['id']),'sha256':digest,'device_id':str(dev['id'])})
    from .work import notify
    notify(c,actor['id'],'report.monthly_ready','Your private monthly measurement summary is ready. Open Measurement reports to view it.','monthly-report:'+rid,channels=['email','push'],details={'report_id':rid,'device_id':str(dev['id'])})
    return rid

def process_due(limit=5,now=None):
    now=now or datetime.now(timezone.utc);completed=0
    with transaction() as c:candidates=rows(c,'SELECT device_id FROM device_report_schedules WHERE enabled AND next_check_at<=:now ORDER BY next_check_at,device_id LIMIT :limit',now=now,limit=max(1,min(100,limit)))
    for candidate in candidates:
        did=candidate['device_id'];version=None
        try:
            with transaction() as c:
                if not one(c,'SELECT id FROM devices WHERE id=:id FOR UPDATE SKIP LOCKED',id=did):continue
                row=one(c,'SELECT * FROM device_report_schedules WHERE device_id=:id AND enabled AND next_check_at<=:now FOR UPDATE SKIP LOCKED',id=did,now=now)
                if not row:continue
                version=row['version'];actor=one(c,'SELECT * FROM profiles WHERE id=:uid AND onboarding_completed_at IS NOT NULL',uid=row['recipient_id'])
                if not actor:raise DomainError('profile_required','Account profile is unavailable.',403)
                dev=device(c,actor,did,write=True)
                if scope(c,dev)!=row['scope'] or row['period_start']<row['enabled_since']:raise DomainError('scope_changed','Report scope changed.',403)
                start=row['period_start'];end=next_month(start)
                if end>now:
                    query(c,'UPDATE device_report_schedules SET next_check_at=:due WHERE device_id=:id',id=did,due=end);continue
                existing=one(c,'SELECT report_id FROM scheduled_report_issues WHERE device_id=:id AND recipient_id=:uid AND period_start=:start',id=did,uid=actor['id'],start=start)
                rid=existing['report_id'] if existing else issue_summary(c,actor,dev,start,end)
                query(c,'UPDATE device_report_schedules SET period_start=:start,next_check_at=:due,last_report_id=:report,last_completed_at=:now,last_error=NULL WHERE device_id=:id',id=did,start=end,due=next_month(end),report=rid,now=now)
                completed+=1
        except Exception as error:
            code=error.code if isinstance(error,DomainError) else type(error).__name__;pause=code in ('not_found','profile_required','scope_changed','report_resident_scope')
            with transaction() as c:
                changed=one(c,"""UPDATE device_report_schedules SET enabled=CASE WHEN :pause THEN false ELSE enabled END,last_error=:error,next_check_at=:retry
                    WHERE device_id=:id AND enabled AND version=:version RETURNING device_id""",id=did,version=version,pause=pause,error=code[:100],retry=now+timedelta(minutes=5))
                if changed and pause:audit(c,None,'report_schedule_paused',did,{'reason':code})
    return completed

def worker_settings(config):
    values=[]
    for name,default,maximum in [('REPORT_SCHEDULER_BATCH_SIZE',5,100),('REPORT_SCHEDULER_TICK_SECONDS',60,3600)]:
        raw=str(config.get(name,default))
        if not raw.isdigit() or not 1<=int(raw)<=maximum:raise ValueError(name+' is outside supported integer bounds')
        values.append(int(raw))
    return tuple(values)
