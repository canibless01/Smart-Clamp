"""Closed Lagos calendar periods; no gap filling or period-boundary proration."""
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from flask import g,request,jsonify
from .db import transaction,one,device,reading_since,DomainError
from .live_auth import authenticated
from .supply_history import bp,usage_summary
LAGOS=ZoneInfo('Africa/Lagos')

def previous_month(dt):
    return dt.replace(year=dt.year-1,month=12) if dt.month==1 else dt.replace(month=dt.month-1)

def calendar_windows(now):
    local=now.astimezone(LAGOS);today=local.replace(hour=0,minute=0,second=0,microsecond=0)
    days=[(today-timedelta(days=n+1),today-timedelta(days=n)) for n in range(7)]
    end=today.replace(day=1);months=[]
    for _ in range(6):
        start=previous_month(end);months.append((start,end));end=start
    return days,months

@bp.get('/api/v1/devices/<device_id>/history-summary')
@authenticated
def history_summary(device_id):
    if request.args:raise DomainError('validation_error','History summary does not accept filters.')
    now=datetime.now(timezone.utc);days,months=calendar_windows(now)
    with transaction() as c:
        d=device(c,g.actor,device_id);since=reading_since(c,g.actor,d)
        daily=[usage_summary(c,d,a,b,since) for a,b in days]
        monthly=[usage_summary(c,d,a,b,since) for a,b in months]
        # This is the maximum of recorded samples, not a claim about unobserved peaks.
        peak=one(c,"""SELECT real_power_mw,occurred_at_ms FROM readings WHERE device_id=:id
          AND occurred_at_ms>=:start AND occurred_at_ms<:end AND real_power_mw IS NOT NULL
          AND quality='valid' AND clock_quality='trusted'
          AND (CAST(:since AS timestamptz) IS NULL OR occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000)
          ORDER BY real_power_mw DESC,occurred_at_ms DESC,id DESC LIMIT 1""",id=d['id'],start=int(days[-1][0].timestamp()*1000),end=int(days[0][1].timestamp()*1000),since=since)
    return jsonify(daily=daily,monthly=monthly,observed_peak=dict(peak) if peak else None,timezone='Africa/Lagos',
        qualification='Closed calendar periods show only recorded, qualified non-overlapping intervals wholly inside each period and your access window. Missing and boundary-crossing time remains unknown. The observed peak is a sample, not the highest possible power between observations.')
