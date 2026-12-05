"""Render the audited, source-traceable register. Status is curated, never inferred from a route count."""
from pathlib import Path
from collections import Counter
import json,re
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'docs/implementation/complete-register.json').read_text())
items=data['items'];assert len({r['id'] for r in items})==len(items)
assert all(r['status'] in ('Built','Partial','Stub','Missing') and r['scope'] in ('Launch','Deferred') for r in items)
for row in items:
 for evidence in row['evidence'].split('; '):
  if evidence and not (ROOT/evidence).exists():raise RuntimeError('Unknown evidence path: '+row['id']+' '+evidence)
def cell(value):return str(value).replace('|','\\|').replace('\n',' ')
lines=['# Complete SmartClamp build register','',f"Updated {data['updated']} (Africa/Lagos). {len(items)} curated requirements across A–Z. This is the authoritative current register; [historical status](BUILD_STATUS-HISTORY-2026-11-27.md) is retained separately.",'','The owner approved a focused electricity launch. Deferred requirements remain in this inventory, with flags off and no claim of launch availability. Preserve the approved light UI and familiar navigation. Status describes the named software path, not provider approval, certification, hardware qualification or live deployment.','', '**Built:** described software path exists and has local evidence. **Partial:** working pieces exist but the complete flow/acceptance is unfinished. **Stub:** schema/page/gate exists without full execution. **Missing:** execution is not implemented. Verified Git checkpoints do not imply production hardware readiness.','', 'The machine-readable source is [complete-register.json](implementation/complete-register.json). [Work packages and scope decisions](IMPLEMENTATION-WORK-PACKAGES.md) explain how another chat can contribute without migration collisions. [Configuration inventory](CONFIGURATION-INVENTORY.md) distinguishes existing settings from required future controls.','','## Status by scope','','| Scope | Built | Partial | Stub | Missing | Total |','|---|---:|---:|---:|---:|---:|']
for scope in ('Launch','Deferred'):
 count=Counter(r['status'] for r in items if r['scope']==scope);lines.append('| '+scope+' | '+' | '.join(str(count[s]) for s in ('Built','Partial','Stub','Missing'))+' | '+str(sum(count.values()))+' |')
lines+=['','Counts are an inventory, not a completion percentage. One missing physical adapter can block several otherwise implemented loops.','', '## Sources and conflict handling','','Read [source reconciliation](IMPLEMENTATION-WORK-PACKAGES.md#source-reconciliation) before applying older document instructions. Business values must be configured, validated and audited; cryptographic integrity and rated hardware constraints remain enforced. The supplement is preserved [verbatim](sources/SmartClamp-Supplement-Complete-Coverage.md).','']
for area in data['areas']:
 lines += ['## '+area['id']+'. '+area['title'],'','Source: '+area['source']+'.','', '| ID / feature | Status / scope | Code evidence and current boundary | Remaining work | Configuration / lane |','|---|---|---|---|---|']
 for r in items:
  if r['area']!=area['id']:continue
  lines.append('| '+cell(r['id']+' '+r['feature'])+' | '+r['status']+' / '+r['scope']+' | '+cell(r['evidence'] or 'No executable implementation identified.')+' | '+cell(r['remaining'])+' | '+cell(r['settings']+'; '+r['lane'])+' |')
lines+=['','## Current external and acceptance boundaries','',
'- Local migrations are through057; see deployment/SQL-CHAT-CATCHUP-2026-12-04.md and deployment/migrations-through-057.json. Expected hashes are not a live deployment receipt. No appliance or schedule migration was added.',
'- The owner relayed live catalog/RLS checks from the SQL chat. This chat has not independently verified all current live hashes, runtime credentials, provider sign-in or deployed database TLS. Auth provider/origin configuration and protected-preview application checks remain outstanding.',
'- Latest local full API checkpoint:167 tests,166 passed and one dedicated SMTP skip. Tools:20 tests,18 passed and two credential-dependent skips. Customer/staff appliance browser contracts, schedule preview and responsive checks passed; see verification/2026-12-05-appliances.md. These are isolated local checks, not live provider or hardware acceptance.',
'- The separate pitch folder contains ten actual-browser sample-data screenshot slides and a16:9 PDF; isolation labels remain visible. No real charges or hardware actions are claimed.',
'- Firmware compilation/native policy tests do not prove production sensing, actuation feedback, BLE, GSM or local-link adapters. Production BOM/driver/feedback/modem details remain requested. Missing measurements remain unknown.',
'- Preserve configured business values, signed-message/receipt checks and qualified electrical bounds. No invented price, savings, appliance attribution or certification is a completion claim.','']
(ROOT/'docs/BUILD_STATUS.md').write_text('\n'.join(lines))
pages=sorted((ROOT/'apps/web/app').glob('**/page.tsx'));routes=['# Current route inventory','','Generated from current App Router files. An existing route does not prove its feature is complete; match it to the register above.','', '| Route | File | Page-specific treatment |','|---|---|---|']
for page in pages:
 route='/'+str(page.parent.relative_to(ROOT/'apps/web/app'));route='/' if route=='/.' else route
 body=page.read_text();treatment='Existing explicit availability gate; not feature completion.' if re.search('UnavailableFeature|FeatureUnavailable|GatedFeature',body) else 'Existing page/shared components retained; see register for functionality and gaps.'
 routes.append('| `'+route+'` | `'+str(page.relative_to(ROOT))+'` | '+treatment+' |')
(ROOT/'docs/implementation/ROUTE-INVENTORY.md').write_text('\n'.join(routes)+'\n')
print('Rendered',len(items),'requirements and',len(pages),'route entries.')
