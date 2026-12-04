"""Own financial history: stable pages and exact CSV, never invented invoices or meter balances."""
import csv,io
from flask import Blueprint,g,request,jsonify,Response,stream_with_context
from .db import transaction,one,rows,uuid_string,DomainError
from .live_auth import authenticated
bp=Blueprint('billing_history',__name__)
SHARED_FIELDS='payment_id,wallet_id,room_label,units_mwh,value_kobo,source,resolution_id,created_at'
def shared_page(uid,before=None,size=100):
    pivot=None
    with transaction() as c:
        if before:
            parts=before.split('.') if isinstance(before,str) else []
            if len(parts)!=2:raise DomainError('invalid_cursor','Use the receipt history links to load older records.')
            payment,wallet=map(uuid_string,parts)
            pivot=one(c,'SELECT created_at,payment_id,wallet_id FROM joint_purchase_receipts WHERE beneficiary_id=:uid AND payment_id=:pid AND wallet_id=:wid',uid=uid,pid=payment,wid=wallet)
            if not pivot:raise DomainError('not_found','Receipt history position not found.',404)
        bound=' AND (created_at,payment_id,wallet_id)<(:at,:pid,:wid)' if pivot else ''
        return rows(c,'SELECT '+SHARED_FIELDS+' FROM joint_purchase_receipts WHERE beneficiary_id=:uid'+bound+' ORDER BY created_at DESC,payment_id DESC,wallet_id DESC LIMIT :size',uid=uid,at=pivot['created_at'] if pivot else None,pid=pivot['payment_id'] if pivot else None,wid=pivot['wallet_id'] if pivot else None,size=size)
def receipt_cursor(row):return str(row['payment_id'])+'.'+str(row['wallet_id'])

@bp.get('/api/v1/users/me/shared-purchase-receipts')
@authenticated
def receipts():
    if set(request.args)-{'before'} or len(request.args.getlist('before'))>1:raise DomainError('invalid_cursor','Use the receipt history links to load older records.')
    items=shared_page(g.actor['id'],request.args.get('before'),101)
    return jsonify(items=items[:100],next_cursor=receipt_cursor(items[99]) if len(items)>100 else None,more_available=len(items)>100,qualification='Your own credited shares only. Exact units/value and recorded source; not a tax invoice or proof of physical room power.')

EXPORTS={
 'electricity':{
  'fields':['payment_id','created_at','currency','amount_kobo','electricity_value_kobo','fee_kobo','markup_kobo','estimated_units_mwh','delivered_units_mwh','payment_state','vending_state','credit_state','credited_at','provider_reference','service_id','meter_hint'],
  'query':"""SELECT p.id AS payment_id,p.created_at,'NGN' AS currency,p.amount_kobo,q.wallet_value_kobo AS electricity_value_kobo,q.fee_kobo,q.markup_kobo,p.units_mwh AS estimated_units_mwh,p.delivered_units_mwh,p.payment_state,p.vending_state,p.credit_state,p.credited_at,p.provider_reference,q.destination_service_id AS service_id,right(q.destination_meter_number,4) AS meter_hint FROM payments p JOIN quotes q ON q.id=p.quote_id WHERE p.payer_id=:uid""",
  'keys':('p.created_at','p.id'),'cursor':('created_at','payment_id')},
 'platform':{
  'fields':['provider_reference','verified_at','paid_at','currency','amount_kobo','plan','cadence','service_start','service_end'],
  'query':"""SELECT h.provider_reference,h.verified_at,h.paid_at,h.currency,h.amount_kobo,q.plan,q.cadence,h.service_start,h.service_end FROM platform_charges h JOIN subscription_quotes q ON q.id=h.quote_id WHERE h.user_id=:uid""",
  'keys':('h.verified_at','h.provider_reference'),'cursor':('verified_at','provider_reference')},
 'shared':{'fields':SHARED_FIELDS.split(','),'query':'SELECT '+SHARED_FIELDS+' FROM joint_purchase_receipts WHERE beneficiary_id=:uid','keys':('created_at','payment_id','wallet_id'),'cursor':('created_at','payment_id','wallet_id')}
}
def export_page(uid,spec,before=None):
    # SQL identifiers are exclusively from the fixed server catalog above.
    bound=' AND ('+','.join(spec['keys'])+')<('+','.join(':cursor'+str(i) for i in range(len(spec['keys'])))+')' if before else ''
    params={'uid':uid,**{'cursor'+str(i):value for i,value in enumerate(before or [])}}
    with transaction() as c:return rows(c,spec['query']+bound+' ORDER BY '+','.join(key+' DESC' for key in spec['keys'])+' LIMIT 1000',**params)
def csv_value(value):
    if value is None:return ''
    if hasattr(value,'isoformat'):return value.isoformat()
    if isinstance(value,str) and (value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n'))):return "'"+value
    return value

def csv_row(values):
    buf=io.StringIO(newline='');csv.writer(buf).writerow([csv_value(value) for value in values]);return buf.getvalue()

@bp.get('/api/v1/users/me/billing-export.csv')
@authenticated
def export():
    kind=request.args.get('kind','electricity')
    if kind not in EXPORTS or set(request.args)-{'kind'} or len(request.args.getlist('kind'))>1:raise DomainError('invalid_export','Choose electricity, platform or shared payment history.')
    uid=str(g.actor['id']);spec=EXPORTS[kind];first=export_page(uid,spec)
    def generate():
        yield '\ufeff'+csv_row(spec['fields'])
        page=first
        while page:
            for row in page:yield csv_row(row.get(field) for field in spec['fields'])
            if len(page)<1000:break
            page=export_page(uid,spec,tuple(page[-1][key] for key in spec['cursor']))
    return Response(stream_with_context(generate()),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename="smartclamp-'+kind+'-history.csv"','Cache-Control':'private, no-store','Pragma':'no-cache','X-Content-Type-Options':'nosniff'})
