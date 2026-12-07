"""Conservative, explicitly configured pace estimate; never a physical cutoff prediction."""
from datetime import datetime,timezone,timedelta
from decimal import Decimal,ROUND_DOWN
from flask import g,request,jsonify
from .db import transaction,one,query,device,reading_since,DomainError
from .live_auth import authenticated
from .supply_history import bp,usage_summary
from .business_rules import resolve,device_scope


def estimate(balance,summary,latest_ms,now_ms,policy):
    result={'days_remaining':None,'reason':None,'coverage':summary.get('coverage') if summary else None}
    if any(policy.get(k) is None for k in ('window_days','minimum_coverage_bps','max_age_minutes')):result['reason']='policy_unconfigured'
    elif balance is None:result['reason']='wallet_unavailable'
    elif not summary or summary['overlapping_intervals']:result['reason']='conflicting_intervals'
    elif not summary['covered_ms'] or summary['covered_ms']*10000 < summary['period_ms']*policy['minimum_coverage_bps']:result['reason']='insufficient_coverage'
    elif latest_ms is None or not 0<=now_ms-latest_ms<=policy['max_age_minutes']*60000:result['reason']='stale_measurements'
    elif summary['measured_mwh'] is None or summary['measured_mwh']<=0:result['reason']='zero_or_unknown_pace'
    else:
        days=(Decimal(balance)*Decimal(summary['covered_ms'])/(Decimal(summary['measured_mwh'])*Decimal(86400000)))
        if days>1000000:result['reason']='estimate_out_of_range'
        else:result['days_remaining']=str(days.quantize(Decimal('.01'),rounding=ROUND_DOWN));result['reason']='estimated'
    return result

@bp.get('/api/v1/devices/<device_id>/credit-estimate')
@authenticated
def credit_estimate(device_id):
    if request.args:raise DomainError('validation_error','This estimate does not accept filters.')
    now=datetime.now(timezone.utc);now_ms=int(now.timestamp()*1000)
    with transaction() as c:
        d=device(c,g.actor,device_id,write=True)
        if d['room_id']:query(c,'SELECT id FROM rooms WHERE id=:id FOR UPDATE',id=d['room_id'])
        query(c,'SELECT id FROM devices WHERE id=:id FOR UPDATE',id=d['id'])
        d=device(c,g.actor,device_id,write=True);scope=device_scope(c,d['id']);since=reading_since(c,g.actor,d)
        rulemap={'window_days':'estimate.window_days','minimum_coverage_bps':'estimate.minimum_coverage_bps','max_age_minutes':'estimate.max_age_minutes'}
        rules={name:resolve(c,key,scope,at=now) for name,key in rulemap.items()};policy={name:r['value'] for name,r in rules.items()}
        wallet=one(c,'SELECT available_mwh,updated_at FROM wallets WHERE device_id=:id',id=d['id'])
        summary=None;latest=None
        if policy['window_days'] is not None:
            start=now-timedelta(days=policy['window_days']);summary=usage_summary(c,d,start,now,since)
            latest=one(c,"""SELECT max(r.occurred_at_ms) AS at FROM usage_postings u JOIN readings r ON r.id=u.reading_id
             WHERE r.device_id=:id AND u.accounting_quality='measured' AND r.quality='valid' AND r.clock_quality='trusted'
             AND u.interval_start_ms>=:start AND r.occurred_at_ms<=:end AND r.occurred_at_ms>u.interval_start_ms
             AND (CAST(:since AS timestamptz) IS NULL OR u.interval_start_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000)""",id=d['id'],start=int(start.timestamp()*1000),end=now_ms,since=since)['at']
        result=estimate(wallet['available_mwh'] if wallet else None,summary,latest,now_ms,policy)
    return jsonify(**result,period=summary,latest_interval_end_ms=latest,policy=policy,wallet_updated_at=wallet['updated_at'] if wallet else None,
        qualification='Estimate extrapolates only the measured covered intervals at their observed pace. Future usage can change; it is not a meter balance or a cutoff, supply, or relay prediction.')
