"""Manually entered appliance records and configured guidance; never measured attribution."""
import re
from urllib.parse import urlparse
from .db import DomainError,uuid_string
CATEGORIES=[{'id':key,'label':label} for key,label in [('lighting','Lighting'),('fan','Fan'),('refrigeration','Refrigerator/freezer'),('air_conditioning','Air conditioning'),('computer','Computer/electronics'),('pump','Pump/motor'),('heating','Heating/cooking'),('other','Other / not listed')]]
EVENTS=[{'id':key,'label':label} for key,label in [('general','General guidance'),('under_voltage','Low-voltage guidance'),('over_voltage','High-voltage guidance'),('over_current','Over-current guidance'),('under_current','Low-current guidance'),('supply_lost','Supply-interruption guidance'),('supply_restored','Supply-restoration guidance'),('device_offline','Offline-device guidance'),('tamper','Tamper-signal guidance')]]

def appliance_fields(data):
    keys={'name','category','rated_power_mw','voltage_sensitive','notes','device_id'}
    if not isinstance(data,dict) or set(data)!=keys:raise DomainError('invalid_appliance','Supply the supported appliance fields.')
    name=data['name'];notes=data['notes'];watts=data['rated_power_mw'];sensitive=data['voltage_sensitive']
    if not isinstance(name,str) or not 1<=len(name.strip())<=100 or not isinstance(notes,str) or len(notes)>1000:raise DomainError('invalid_appliance','Enter a name up to 100 characters and notes up to 1000 characters.')
    if data['category'] not in [c['id'] for c in CATEGORIES]:raise DomainError('invalid_appliance','Choose a supported category or Other.')
    if watts is not None and(type(watts) is not int or not 1<=watts<=1000000000000):raise DomainError('invalid_appliance','Rated power must be positive integer milliwatts or unknown.')
    if sensitive is not None and type(sensitive) is not bool:raise DomainError('invalid_appliance','Sensitivity must be explicitly yes, no or unknown.')
    return {**data,'name':name.strip(),'device_id':uuid_string(data['device_id']) if data['device_id'] is not None else None}

def guidance_rules(value):
    if not isinstance(value,list) or len(value)>24:raise DomainError('invalid_rule','Supply at most 24 guidance rules.')
    seen=set()
    for rule in value:
        if not isinstance(rule,dict) or set(rule)!={'id','event_type','category','title','steps','source_url'}:raise DomainError('invalid_rule','Supply each rule identifier, event, category, title, checklist and optional reference.')
        if not isinstance(rule['id'],str) or not re.fullmatch('[a-z][a-z0-9_-]{0,39}',rule['id']) or rule['id'] in seen:raise DomainError('invalid_rule','Guidance identifiers must be unique short references.')
        if rule['event_type'] not in [e['id'] for e in EVENTS] or rule['category'] not in ['all']+[c['id'] for c in CATEGORIES]:raise DomainError('invalid_rule','Choose a supported guidance topic and appliance category.')
        if not isinstance(rule['title'],str) or not 1<=len(rule['title'].strip())<=120 or not isinstance(rule['steps'],list) or not 1<=len(rule['steps'])<=8 or any(not isinstance(s,str) or not 1<=len(s.strip())<=500 for s in rule['steps']):raise DomainError('invalid_rule','Give a bounded title and one to eight checklist steps.')
        url=rule['source_url']
        if url is not None:
            if not isinstance(url,str) or len(url)>500:raise DomainError('invalid_rule','Use a public HTTPS documentation reference or leave it blank.')
            try:
                parsed=urlparse(url)
                # Accessing hostname/port can itself raise for malformed IPv6,
                # Unicode authority delimiters or invalid/out-of-range ports.
                hostname=parsed.hostname
                _=parsed.port
            except ValueError:
                raise DomainError('invalid_rule','Use a valid HTTPS documentation reference.')
            if parsed.scheme!='https' or not hostname or parsed.username or parsed.password or '\\' in url or any(ord(c)<33 or ord(c)==127 for c in url):raise DomainError('invalid_rule','References must use HTTPS without credentials, backslashes or whitespace.')
        seen.add(rule['id'])
    return value
