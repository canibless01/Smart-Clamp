"""Export implemented route surface separately from the broader product contract."""
import sys,pathlib,re,yaml,json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'apps/api'))
from app import create_app
app=create_app({'DATABASE_URL':''})
paths={};routes=[]
public={'live_payments.unsupported_webhook', 'live_auth.oauth_start', 'live_auth.oauth_exchange', 'live_payments.webhook', 'live_auth.phone_recovery', 'live_payments.quote', 'live_auth.refresh', 'automation.policy_receipt', 'firmware.download', 'live_devices.receipt', 'business_rules.public_settings', 'live_payments.payment_public', 'live_resources.organization', 'spec', 'health', 'live_resources.electricity_providers', 'live_auth.recovery', 'live_resources.meter_validate', 'live_payments.transfer_instructions', 'firmware.firmware_receipt', 'live_auth.verify_phone', 'live_devices.events', 'live_auth.complete_phone_recovery', 'prepaid.receipt', 'live_auth.auth_options', 'live_auth.login', 'live_devices.poll', 'email_receipts.resend_receipt', 'live_auth.signup', 'live_workflows.capabilities', 'reports.public_report'}
for rule in sorted(app.url_map.iter_rules(),key=lambda r:r.rule):
    if not rule.rule.startswith('/api/v1/'):continue
    path=rule.rule[len('/api/v1'):];params=re.findall(r'<(?:[^:>]+:)?([^>]+)>',path);path=re.sub(r'<(?:[^:>]+:)?([^>]+)>',r'{\1}',path)
    for method in sorted(rule.methods-{'OPTIONS','HEAD'}):
        endpoint=rule.endpoint.rsplit('.',1)[-1];op={'operationId':rule.endpoint.replace('.','_')+'_'+method.lower()+'_'+re.sub(r'[^a-zA-Z0-9]+','_',path).strip('_'),'summary':endpoint.replace('_',' ').capitalize(),'security':[] if rule.endpoint in public else [{'bearerAuth':[]}], 'responses':{str(code):{'description':desc,'content':{'application/json':{'schema':{'type':'object','additionalProperties':True}}}} for code,desc in [(200,'Committed result or current record'),(201,'Created record, when applicable'),(202,'Accepted or verification/pending outcome, when applicable'),(400,'Invalid request'),(401,'Authentication or verification required'),(403,'Role/scope/entitlement denied'),(404,'Resource not found within authorized scope'),(409,'State conflict or idempotency mismatch'),(422,'Unsupported action or missing qualification'),(429,'Rate limited'),(503,'Integration, rollout or database unavailable')]}}
        if params:op['parameters']=[{'name':p,'in':'path','required':True,'schema':{'type':'string'}} for p in params]
        if method in ('POST','PATCH','PUT'):op['requestBody']={'required':True,'content':{'application/json':{'schema':{'type':'object','additionalProperties':True}}}}
        paths.setdefault(path,{})[method.lower()]=op;routes.append({'method':method,'path':'/api/v1'+path,'handler':rule.endpoint})

paths['/users/me/shared-purchase-receipts']['get']['parameters']=[{'name':'before','in':'query','schema':{'type':'string','maxLength':73},'description':'Previous next_cursor from this user’s own receipt history. Other-account cursors return not found.'}]
paths['/billing/allocation-reviews']['get']['parameters']=[{'name':'before','in':'query','schema':{'type':'string','format':'uuid'},'description':'Previous next_cursor; every page rechecks participant or finance access.'}]
paths['/users/me/billing-export.csv']['get']['parameters']=[{'name':'kind','in':'query','schema':{'type':'string','enum':['electricity','platform','shared'],'default':'electricity'}}]
paths['/users/me/billing-export.csv']['get']['responses']['200']={'description':'Complete private own-account CSV with exact integer mWh/kobo, empty unknown fields and spreadsheet-safe text. Not a tax invoice or meter-balance report.','content':{'text/csv':{'schema':{'type':'string'}}}}
paths['/users/me/subscription/charges']['get']['parameters'] = [{'name':'before','in':'query','schema':{'type':'string','maxLength':128},'description':'Previous next_cursor from this account’s verified charge history; another account’s reference returns not found.'}]
paths['/devices/{device_id}/trust']['get']['parameters'].append({'name':'chain_cursor','in':'query','schema':{'type':'string','maxLength':1024},'description':'Next bounded chain page; scope is rechecked. A page is not whole-chain or metrology verification.'})
paths['/devices/{device_id}/events']['get']['parameters'] += [
    {'name':'limit','in':'query','schema':{'type':'integer','minimum':1,'maximum':100,'default':50}},
    {'name':'cursor','in':'query','schema':{'type':'string','maxLength':2048},'description':'Opaque page reference bound to device/date filters. Each page rechecks current scope.'},
    {'name':'from_ms','in':'query','schema':{'type':'integer','minimum':0},'description':'Inclusive timestamp in milliseconds; requires to_ms.'},
    {'name':'to_ms','in':'query','schema':{'type':'integer','minimum':1},'description':'Exclusive timestamp in milliseconds; requires from_ms. Unknown timestamps cannot be placed in the range.'},
]

def body(path,method,properties,required):
    paths[path][method]['requestBody']={'required':True,'content':{'application/json':{'schema':{'type':'object','properties':properties,**({'required':required} if required else {}),'additionalProperties':False}}}}
string={'type':'string'};uid={'type':'string','format':'uuid'}
appliance={'type':'object','additionalProperties':False,'required':['name','category','rated_power_mw','voltage_sensitive','notes','device_id'],'properties':{'name':{'type':'string','minLength':1,'maxLength':100},'category':{'type':'string','enum':['lighting','fan','refrigeration','air_conditioning','computer','pump','heating','other']},'rated_power_mw':{'type':'integer','nullable':True,'minimum':1,'maximum':1000000000000},'voltage_sensitive':{'type':'boolean','nullable':True},'notes':{'type':'string','maxLength':1000},'device_id':{**uid,'nullable':True}}}
for path,method in [('/users/me/appliances','post'),('/users/me/appliances/{item_id}','put')]:body(path,method,{'expected_version':{'type':'integer','minimum':0},'appliance':appliance},['expected_version','appliance'])
body('/users/me/appliances/{item_id}','delete',{'expected_version':{'type':'integer','minimum':0}},['expected_version'])
paths['/devices/{device_id}/credit-estimate']['get']['description']='Financially scoped estimate from configured coverage and freshness policies and measured intervals; null if unqualified. Not a meter balance or cutoff prediction.'
paths['/devices/{device_id}/history-summary']['get']['description']='Seven closed Lagos days and six closed Lagos months of wholly contained trusted measured intervals, coverage and observed sample peak; unknown gaps are not filled.'
paths['/devices/{device_id}/usage-comparison']['get']['parameters'].append({'name':'days','in':'query','schema':{'type':'integer','enum':[1,7,30],'default':7},'description':'Equal rolling periods; only wholly contained measured intervals count. Missing coverage is unknown.'})
paths['/devices/{device_id}/viewer-access']['get']['parameters'].append({'name':'before_id','in':'query','schema':{'type':'string','pattern':'^[0-9]{1,19}$'},'description':'Use the returned older-page cursor; current resident authority is rechecked on every page.'})
body('/ops/staff/{user_id}/role','post',{'expected_role':string,'role':{'type':'string','enum':['homeowner','landlord','tenant','installer','nepa_staff','internal_ops','internal_finance','internal_support','internal_engineering','internal_superadmin']},'reason':{'type':'string','minLength':10,'maxLength':1000},'confirmed':{'type':'boolean','enum':[True]}},['expected_role','role','reason','confirmed'])
body('/billing/allocation-reviews/{review_id}/claim','post',{'version':{'type':'integer','minimum':1}},['version'])
body('/billing/allocation-reviews/{review_id}/assignment','post',{'version':{'type':'integer','minimum':1},'action':{'type':'string','enum':['release','assign']},'assignee_id':uid},['version','action'])
body('/billing/allocation-reviews/{review_id}/proposal','post',{'version':{'type':'integer','minimum':1},'party_note':{'type':'string','minLength':10,'maxLength':1000},'items':{'type':'array','minItems':1,'maxItems':50,'items':{'type':'object','additionalProperties':False,'required':['wallet_id','share_bps'],'properties':{'wallet_id':uid,'share_bps':{'type':'integer','minimum':1,'maximum':10000}}}}},['version','party_note','items'])
body('/billing/allocation-reviews/{review_id}/consent','post',{'version':{'type':'integer','minimum':1},'proposal_id':uid,'accepted':{'type':'boolean'}},['proposal_id','accepted'])
body('/billing/allocation-reviews/{review_id}/release','post',{'version':{'type':'integer','minimum':1},'proposal_id':uid,'review_confirmed':{'type':'boolean','enum':[True]}},['version','proposal_id','review_confirmed'])
body('/payments/quotes/{quote_id}/allocation','post',{'gift_consent':{'type':'boolean','enum':[True]},'items':{'type':'array','minItems':2,'maxItems':50,'items':{'type':'object','additionalProperties':False,'required':['wallet_id','share_bps'],'properties':{'wallet_id':uid,'share_bps':{'type':'integer','minimum':1,'maximum':10000}}}}},['items','gift_consent'])
body('/users/me/subscription/checkout','post',{'quote_id':uid,'accept_recurring':{'type':'boolean','enum':[True]}},['quote_id','accept_recurring'])
body('/users/me/subscription/quotes','post',{'plan':{'type':'string','enum':['basic','basic_pro','pro']},'cadence':{'type':'string','enum':['monthly','quarterly','yearly']}},['plan','cadence'])
body('/devices/{device_id}/report-schedule','post',{'enabled':{'type':'boolean'},'expected_version':{'type':'integer','minimum':0}},['enabled','expected_version'])
body('/disputes/{dispute_id}/workflow','post',{'action':{'type':'string','enum':['claim','assign','release','respond','escalate','close_no_adjustment','reopen']},'version':{'type':'integer','minimum':1},'assignee_id':uid,'note':{'type':'string','minLength':1,'maxLength':4000}},['action','version','note'])
body('/disputes','post',{'bill_id':uid,'note':{'type':'string','minLength':1,'maxLength':4000}},['bill_id','note'])
body('/support/tickets/{ticket_id}/workflow','post',{'action':{'type':'string','enum':['claim','assign','release','waiting_customer','waiting_provider','resolve','reopen']},'version':{'type':'integer','minimum':1},'assignee_id':uid,'note':{'type':'string','minLength':1,'maxLength':4000}},['action','version','note'])
body('/devices/claim','post',{'claim_code':{'type':'string','minLength':32,'maxLength':128},'room_id':uid},['claim_code'])
body('/meters/validate','post',{'meter_number':{'type':'string','pattern':'^[0-9]{6,20}$'},'service_id':string,'utility_type':{'type':'string','enum':['electricity']}},['meter_number'])
body('/meters/link','post',{'meter_number':{'type':'string','pattern':'^[0-9]{6,20}$'},'service_id':string},['meter_number'])
body('/meters/{linked_meter_id}/manual-reading','post',{'reading_kwh':{'oneOf':[{'type':'string','pattern':r'^[0-9]{1,12}(\.[0-9]{1,6})?$'},{'type':'integer','minimum':0,'maximum':999999999999}]},'recorded_at':{'type':'string','format':'date-time'}},['reading_kwh','recorded_at'])
paths['/meters/{linked_meter_id}/manual-reading']['post']['parameters'].append({'name':'Idempotency-Key','in':'header','required':True,'schema':{'type':'string','maxLength':128},'description':'Reuse for the same entry after an uncertain response.'})
paths['/meters/{linked_meter_id}/manual-reading']['get']['description']='Own meter only; cursor-paged customer-entered cumulative readings, explicitly manual. No usage or live balance is inferred.'
paths['/meters/{linked_meter_id}/manual-reading']['get']['parameters'].append({'name':'cursor','in':'query','schema':{'type':'string','maxLength':1024},'description':'Next page reference bound to this meter; ownership is rechecked on every page.'})

body('/payments/quotes','post',{'destination_token':string,'amount_kobo':{'type':'integer','minimum':100,'maximum':100000000},'utility_type':{'type':'string','enum':['electricity']}},['destination_token','amount_kobo'])
body('/payments/checkout','post',{'quote_id':uid,'payer_email':{'type':'string','format':'email'},'return_path':string},['quote_id','payer_email'])
body('/devices/{device_id}/relay','post',{'state':{'type':'string','enum':['on','off']},'authorization_ref':uid},['state','authorization_ref'])
body('/devices/{device_id}/viewers','post',{'viewer_phone':{'type':'string','maxLength':32},'viewer_email':{'type':'string','format':'email','maxLength':254},'expires_in_hours':{'type':'integer','nullable':True,'minimum':1,'maximum':8760}},[])
body('/invitations/accept','post',{'token':string},['token'])
body('/reports','post',{'device_id':uid,'period_start':{'type':'string','format':'date'},'period_end':{'type':'string','format':'date'}},['device_id','period_start','period_end'])
body('/jobs/{job_id}/actions','post',{
    'action':{'type':'string','enum':['assign','start','fail_diagnostics','submit','rma','close','reopen']},
    'expected_version':{'type':'integer','minimum':1},'assignee_id':uid,
    'note':{'type':'string','minLength':10,'maxLength':4000}},['action','expected_version','note'])
for path in ['/auth/signup','/auth/login']:
    props={'phone':{'type':'string','pattern':r'^\+[1-9]\d{7,14}$'},'email':{'type':'string','format':'email'},'password':{'type':'string','minLength':8}}
    required=['password']
    if path.endswith('signup'):
        props.update({'invitation_token':{'type':'string','minLength':32,'maxLength':128},'role':{'type':'string','enum':['homeowner','tenant','landlord','agent','referrer']},'full_name':string,'accepted_terms':{'type':'boolean','enum':[True]},'terms_version':string,'privacy_version':string})
        required+=['role','full_name','accepted_terms','terms_version','privacy_version']
    body(path,'post',props,required)
    paths[path]['post']['requestBody']['content']['application/json']['schema']['oneOf']=[{'required':['phone'],'not':{'required':['email']}},{'required':['email'],'not':{'required':['phone']}}]
body('/auth/onboarding','post',{'invitation_token':{'type':'string','minLength':32,'maxLength':128},'full_name':string,'role':string,'accepted_terms':{'type':'boolean','enum':[True]},'terms_version':string,'privacy_version':string},['full_name','accepted_terms','terms_version','privacy_version'])
body('/auth/oauth/start','post',{'code_challenge':string,'flow_id':string},['code_challenge','flow_id'])
body('/auth/oauth/exchange','post',{'code':string,'code_verifier':string},['code','code_verifier'])
for path in ['/auth/email/enroll','/auth/email/verify']:
    body(path,'post',{'email':{'type':'string','format':'email'},'code':{'type':'string','pattern':r'^\d{6,10}$'}},['email','code'] if path.endswith('verify') else ['email'])
for path,method,mime in [('/device/firmware/download','post','application/octet-stream'),('/exports/{export_id}','get','text/csv')]:
    paths[path][method]['responses']['200']={'description':'Authenticated stored artifact bytes','content':{mime:{'schema':{'type':'string','format':'binary'}}}}
paths['/users/me/live']['get']['responses']['200']={'description':'Authenticated scoped snapshots over a bounded server-sent event stream; no token in the URL.','content':{'text/event-stream':{'schema':{'type':'string'}}}}
spec={'openapi':'3.0.3','info':{'title':'SmartClamp implemented API surface','version':'0.3.0','description':'Implemented route surface. Response objects are intentionally open where typed schemas are not yet reconciled. See docs/API-RUNTIME.md and docs/LAUNCH-READINESS.md. This is not proof that every operation in the broader product contract is implemented.'},'servers':[{'url':'/api/v1'}],'components':{'securitySchemes':{'bearerAuth':{'type':'http','scheme':'bearer'}}},'paths':paths}
(root/'contracts/runtime-openapi.yaml').write_text(yaml.safe_dump(spec,sort_keys=False,allow_unicode=True));(root/'contracts/runtime-routes.json').write_text(json.dumps(routes,indent=2)+'\n');print('Exported implemented operations:',len(routes))
