"""Private manual inventory with CAS; no per-appliance metrology or control is fabricated."""
import uuid
from datetime import datetime,timezone
from flask import Blueprint,g,request,jsonify
from .db import transaction,one,rows,query,audit,json_text,device,DomainError,uuid_string
from .live_auth import authenticated
from .idempotency import idempotent
from .appliance_model import appliance_fields,CATEGORIES,EVENTS
bp=Blueprint('appliances',__name__)

def inventory(c,lock=False):
    if lock:query(c,'SELECT pg_advisory_xact_lock(hashtextextended(:key,0))',key='account-preferences:'+g.actor['id'])
    row=one(c,'SELECT value,version FROM user_preferences WHERE user_id=:uid'+(' FOR UPDATE' if lock else ''),uid=g.actor['id'])
    value=row['value'] if row else {}
    if not isinstance(value,dict):raise DomainError('inventory_unavailable','The appliance inventory needs an operator review.',503)
    items=value.get('appliances',[])
    if not isinstance(items,list):raise DomainError('inventory_unavailable','The appliance inventory needs an operator review.',503)
    return items,row['version'] if row else 0

def commit(c,items,action,item_id,fields):
    query(c,"INSERT INTO user_preferences(user_id,value) VALUES(:uid,CAST(:value AS jsonb)) ON CONFLICT(user_id) DO UPDATE SET value=user_preferences.value||excluded.value,version=user_preferences.version+1,updated_at=now()",uid=g.actor['id'],value=json_text({'appliances':items}))
    audit(c,g.actor['id'],action,g.actor['id'],{'appliance_id':item_id,'changed_fields':fields,'source':'user_entered'})
    return one(c,'SELECT version FROM user_preferences WHERE user_id=:uid',uid=g.actor['id'])['version']

def expected(data,version):
    if not isinstance(data,dict) or type(data.get('expected_version')) is not int or data['expected_version']!=version:raise DomainError('version_conflict','Account settings changed. Refresh and review before saving your appliance draft.',409)

@bp.route('/api/v1/users/me/appliances',methods=['GET','POST'])
@authenticated
@idempotent
def collection():
    with transaction() as c:
        items,version=inventory(c,request.method=='POST')
        if request.method=='GET':
            eligible=rows(c,"""SELECT d.id,d.profile,r.label AS room_label FROM devices d LEFT JOIN rooms r ON r.id=d.room_id
                WHERE (d.owner_id=:uid AND NOT EXISTS(SELECT 1 FROM occupancies o WHERE o.room_id=d.room_id AND o.end_at IS NULL AND o.tenant_id<>:uid))
                OR EXISTS(SELECT 1 FROM occupancies o WHERE o.room_id=d.room_id AND o.tenant_id=:uid AND o.end_at IS NULL) ORDER BY d.id""",uid=g.actor['id'])
            from .business_rules import resolve
            warning=None
            try:guidance=resolve(c,'appliances.guidance_rules')
            except DomainError:guidance={'value':None,'source':'unavailable','version':None};warning='Configured guidance is unavailable. Your own appliance inventory is still shown.'
            return jsonify(items=items,version=version,eligible_devices=eligible,categories=CATEGORIES,events=EVENTS,guidance=guidance['value'],guidance_source={'source':guidance['source'],'version':guidance['version']},guidance_warning=warning,
                source='user_entered',measured_attribution_available=False,qualification='Names, ratings and sensitivity are manually entered. Rated power is not measured consumption or proof of which appliance used the most energy. A checklist never clears a device protection restriction.')
        data=request.get_json();expected(data,version)
        if set(data)!={'expected_version','appliance'}:raise DomainError('invalid_appliance','Supply one appliance and the current account-settings version.')
        fields=appliance_fields(data['appliance'])
        if len(items)>=50:raise DomainError('inventory_capacity','This account supports up to 50 appliance records.',409)
        if fields['device_id']:device(c,g.actor,fields['device_id'],write=True)
        now=datetime.now(timezone.utc).isoformat();item={'id':str(uuid.uuid4()),**fields,'source':'user_entered','created_at':now,'updated_at':now}
        new_version=commit(c,[*items,item],'appliance_added',item['id'],list(fields))
    return jsonify(item=item,version=new_version),201

@bp.route('/api/v1/users/me/appliances/<item_id>',methods=['PUT','DELETE'])
@authenticated
@idempotent
def item(item_id):
    item_id=uuid_string(item_id)
    with transaction() as c:
        items,version=inventory(c,True);data=request.get_json();expected(data,version)
        old=next((value for value in items if value['id']==item_id),None)
        if not old:raise DomainError('not_found','Appliance record not found.',404)
        if request.method=='DELETE':
            if set(data)!={'expected_version'}:raise DomainError('invalid_appliance','Supply only the current account-settings version.')
            new_version=commit(c,[value for value in items if value['id']!=item_id],'appliance_removed',item_id,[])
            return jsonify(status='removed',version=new_version)
        if set(data)!={'expected_version','appliance'}:raise DomainError('invalid_appliance','Supply one appliance and the current account-settings version.')
        fields=appliance_fields(data['appliance'])
        # A historical association is not permission to inspect a new resident's readings.
        if fields['device_id'] and fields['device_id']!=old.get('device_id'):device(c,g.actor,fields['device_id'],write=True)
        updated={**old,**fields,'source':'user_entered','updated_at':datetime.now(timezone.utc).isoformat()}
        changed=[key for key in fields if fields[key]!=old.get(key)]
        if not changed:return jsonify(item=old,version=version)
        new_version=commit(c,[updated if value['id']==item_id else value for value in items],'appliance_updated',item_id,changed)
    return jsonify(item=updated,version=new_version)
