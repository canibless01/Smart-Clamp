"""Bounded, scope-rechecked measurement pages; cursor is not authority."""
import base64,json
from datetime import datetime,timezone
from flask import request
from .db import rows,uuid_string,DomainError,reading_since
MAX_MS=253402300799999

def parameters(device_id):
    if set(request.args)-{'limit','cursor','from_ms','to_ms'} or any(len(request.args.getlist(k))!=1 for k in request.args):
        raise DomainError('validation_error','Use one value for each supported measurement filter.')
    try:
        size=int(request.args.get('limit','50'))
        if not 1<=size<=100:raise ValueError()
        start=int(request.args['from_ms']) if 'from_ms' in request.args else None
        end=int(request.args['to_ms']) if 'to_ms' in request.args else None
        if (start is None)!=(end is None) or start is not None and not 0<=start<end<=MAX_MS:raise ValueError()
    except (ValueError,TypeError):raise DomainError('validation_error','Choose 1–100 records and an increasing pair of epoch-millisecond bounds.')
    cursor=request.args.get('cursor');anchor=datetime.now(timezone.utc);at=None;rid=None
    if cursor:
        try:
            if len(cursor)>2048:raise ValueError()
            data=json.loads(base64.b64decode(cursor+'='*(-len(cursor)%4),altchars=b'-_',validate=True))
            if set(data)!={'device','from','to','at','id','as_of'} or data['device']!=device_id or data['from']!=start or data['to']!=end:raise ValueError()
            at=data['at'];rid=uuid_string(data['id']);anchor=datetime.fromisoformat(data['as_of'])
            if at is not None and (type(at) is not int or not 0<=at<=MAX_MS):raise ValueError()
            if anchor.tzinfo is None or anchor>datetime.now(timezone.utc):raise ValueError()
        except (ValueError,TypeError,KeyError,UnicodeError,DomainError):raise DomainError('invalid_cursor','This measurement page reference is invalid or belongs to different filters.')
    return size,start,end,cursor,anchor,at,rid

def measurement_page(c,actor,dev):
    size,start,end,cursor,anchor,at,rid=parameters(str(dev['id']))
    result=rows(c,"""SELECT r.id,r.occurred_at_ms,r.quality,r.clock_quality,r.voltage_mv,r.current_ma,r.real_power_mw,r.import_mwh,r.export_mwh
      FROM readings r WHERE r.device_id=:device AND r.received_at<=:anchor
      AND(CAST(:since AS timestamptz) IS NULL OR r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000)
      AND(CAST(:start AS bigint) IS NULL OR r.occurred_at_ms>=:start AND r.occurred_at_ms<:end)
      AND(NOT :paging OR (CAST(:at AS bigint) IS NULL AND r.occurred_at_ms IS NULL AND r.id<CAST(:rid AS uuid))
        OR(CAST(:at AS bigint) IS NOT NULL AND(r.occurred_at_ms<:at OR r.occurred_at_ms=:at AND r.id<CAST(:rid AS uuid) OR r.occurred_at_ms IS NULL)))
      ORDER BY r.occurred_at_ms DESC NULLS LAST,r.id DESC LIMIT :limit""",device=dev['id'],anchor=anchor,since=reading_since(c,actor,dev),start=start,end=end,paging=bool(cursor),at=at,rid=rid,limit=size+1)
    more=len(result)>size;items=result[:size];next_cursor=None
    if more:
        last=items[-1];payload={'device':str(dev['id']),'from':start,'to':end,'at':last['occurred_at_ms'],'id':str(last['id']),'as_of':anchor.isoformat()}
        next_cursor=base64.urlsafe_b64encode(json.dumps(payload,separators=(',',':')).encode()).decode().rstrip('=')
    return {'items':items,'next_cursor':next_cursor,'as_of':anchor,'period':{'from_ms':start,'to_ms':end,'end_exclusive':True},
        'qualification':'Only loaded observations are shown. Missing intervals and unknown timestamps are not zero usage. Every page rechecks current access.'}
