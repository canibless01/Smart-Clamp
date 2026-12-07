"""Owner-authorized manual reading pagination; cursors never grant access."""
import base64,json
from datetime import datetime,timezone
from flask import request
from .db import DomainError,uuid_string,rows

SIZE=50

def decode_cursor(meter):
    if set(request.args)-{'cursor'} or len(request.args.getlist('cursor'))>1:
        raise DomainError('validation_error','Use one manual-reading page reference.')
    raw=request.args.get('cursor')
    if raw is None:return datetime.now(timezone.utc),None,None
    try:
        if not raw or len(raw)>1024:raise ValueError()
        data=json.loads(base64.b64decode(raw+'='*(-len(raw)%4),altchars=b'-_',validate=True))
        if set(data)!={'meter','at','id','as_of'} or data['meter']!=meter:raise ValueError()
        rid=uuid_string(data['id']);at=datetime.fromisoformat(data['at']);anchor=datetime.fromisoformat(data['as_of'])
        if at.utcoffset() is None or anchor.utcoffset() is None or anchor>datetime.now(timezone.utc):raise ValueError()
        return anchor,at,rid
    except (ValueError,TypeError,KeyError,UnicodeError,DomainError,OverflowError):
        raise DomainError('invalid_cursor','This reading page reference is invalid or belongs to another meter.')

def page(c,meter,uid,anchor,at,rid):
    result=rows(c,"""SELECT id,reading_kwh,recorded_at,created_at FROM manual_readings
      WHERE linked_meter_id=:meter AND entered_by=:uid AND created_at<=:anchor
      AND (CAST(:at AS timestamptz) IS NULL OR (recorded_at,id)<(CAST(:at AS timestamptz),CAST(:rid AS uuid)))
      ORDER BY recorded_at DESC,id DESC LIMIT :limit""",meter=meter,uid=uid,anchor=anchor,at=at,rid=rid,limit=SIZE+1)
    items=result[:SIZE];cursor=None
    if len(result)>SIZE:
        last=items[-1];payload={'meter':meter,'at':last['recorded_at'].isoformat(),'id':str(last['id']),'as_of':anchor.isoformat()}
        cursor=base64.urlsafe_b64encode(json.dumps(payload,separators=(',',':')).encode()).decode().rstrip('=')
    return {'items':[{**r,'source':'manual'} for r in items], 'next_cursor':cursor, 'as_of':anchor}
