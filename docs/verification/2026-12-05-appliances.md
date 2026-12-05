# Private appliance inventory and configured guidance — 5 December 2026

G08 is now Built in the software register. Launch totals:66 Built,85 Partial,1 Stub,36 Missing (188). Of the earlier86 Partial requirements, D05 and P03 are complete;84 remain partial, with F07 newly partial. These are counts, not completion percentages. Live acceptance and production hardware are separate.

The customer journey is Settings → Manage my appliances → Add/edit a private record. Electrical-event actions can open the corresponding checklist topic with a current eligible device filter. The query selects a topic; it does not assert a present fault. Nameplate power and sensitivity are manual, optional and unknown until entered. There is no sensor-based appliance identification or consumption ranking. Household records are not shown to other accounts. Device associations require current write authority; retained historical associations do not grant readings.

Administrators publish reviewed topic/category guidance using structured fields in Business settings. Catalogue defaults empty; invalid optional guidance stays unavailable without hiding inventory. Local checklist ticks never send commands, clear protection or prove safety. Existing user-preferences CAS and audited rule storage are reused; no new SQL beyond057.

Verification:

- Full isolated API:167 tests,166 passed, one dedicated SMTP skip. Covers private CRUD, wrong-account denial, device authorization, typed unknowns, stale and concurrent edit protection, preserving other preferences, audit redaction and configured guidance validation.
- Tools:20 tests,18 passed, two credential-dependent skips.
- Customer browser contract: CRUD, version-conflict draft preservation, unknowns, local checklist without device mutations,390/768/1440 overflow checks and no serious/critical findings in the scoped guidance accessibility scan.
- Staff browser contract: configure and publish topic/category/source/checklist through ordinary fields and reload published values;390/768/1440 overflow checks.
- Existing schedule customer/staff/helper browser contracts passed after the shared staff-editor change.
- Production Next build and contract/native verifier passed. The verifier needs the repository virtualenv on PATH.

These browser tests use intercepted API contracts; the API suite separately uses isolated PostgreSQL/Auth fixtures. They do not replace live accounts/provider delivery or physical hardware acceptance. Approved manufacturer/installer content still needs publishing.

Changed files in this checkpoint:

- `apps/api/app/__init__.py`
- `apps/api/app/appliance_model.py`
- `apps/api/app/appliances.py`
- `apps/api/app/business_rules.py`
- `apps/api/tests/test_appliances.py`
- `apps/web/app/experience.css`
- `apps/web/app/ops/settings/page.tsx`
- `apps/web/app/settings/appliances/page.tsx`
- `apps/web/app/settings/page.tsx`
- `apps/web/components/ApplianceGuidanceEditor.tsx`
- `apps/web/components/ApplianceInventory.tsx`
- `apps/web/components/FormSelect.tsx`
- `apps/web/lib/experience-actions.ts`
- `apps/web/tests/appliance-inventory.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/FULL-REMAINING-2026-12-04.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/implementation/ROUTE-INVENTORY.md`
- `docs/implementation/complete-register.json`
- `docs/verification/2026-12-05-appliances.md`
- `tools/check_config.py`
- `tools/export_runtime_contract.py`
- `tools/render_build_register.py`
- `tools/tests/test_check_config.py`

Screens touched: customer Settings discovery, new private appliance page, shared electrical-event guidance actions, staff Business settings guidance editor. Other public, demo, usage, control, wallet, landlord, staff and installer screens retain the approved UI because this requirement does not require their redesign. Pitch screenshots are unchanged and remain in the separate pitch folder.

Register consistency follow-up: the JSON source still had the old D05/P03/F07 statuses even though the detailed handoff had their newer evidence. Those three rows are now reconciled, and a tools test checks every requirement status and published count against the curated source. Totals remain66/85/1/36. Tools now21 tests,19 passed, two credential-dependent skips. Changed additionally: `tools/tests/test_build_register.py`.
