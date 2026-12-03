# Optional new-vend sharing — 3 December 2026 (Africa/Lagos)

The Wallet quote now offers optional sharing of a new central-meter purchase. A resident payer chooses exact percentages or equal shares and explicitly agrees to pay them as gifts. Individual purchase remains the default. Other residents’ balances, contacts and tokens remain private; an occupied room’s landlord cannot spend on behalf of the tenant.

The immutable allocation freezes recipient residency and meter identity before gateway initialization. Checkout and fulfilment recheck those facts. Units are estimates until the actual vending response, and credit remains reserved until the existing meter-entry confirmation. Actual delivered mWh and electricity value are divided with exact conserved rounding; each beneficiary receives a funding lot, balanced journal, private receipt and in-app credit notice with a direct receipt action. The receipt states when meter entry was a payer attestation. Credit does not claim physical relay state. Previously issued offline allowances and existing balances are never transferred.

## Proof

- Final full API: **138 tests, 137 passed, one dedicated SMTP class skipped**. Four shared-purchase cases cover exact actual-vend conservation, duplicates, resident/landlord authority, changed occupancy, paused-feature prevention of new charges and private beneficiary receipts. Existing independent-payment/prepaid tests also passed.
- Production Next build passed with the approved layout retained.
- Final browser run: **three passed, one skipped**. Actual isolated Auth/API/PostgreSQL plus test-only provider HTTP. The two-tenant journey covers quote → equal split → gift consent → hosted checkout → signed provider event → actual vend → explicit meter-entry attestation → private recipient receipts. Widths 390, 768 and 1440 have no overflow. Existing correct-wallet/stale-target and unsupported-control action guards passed. The monthly-report fixture case was skipped because this run did not request a report fixture; it is not counted as a pass.
- Tools: 13 tests, 11 passed, two remote-management credential skips.
- Runtime contract: 175 operations. SQL bundle through 055 generated with tracked hashes. 055 applied only to the isolated local stack. No external Supabase mutation, real merchant charge, external notification, hardware operation or manual publication.

## Remaining work and enablement

`SHARED_PURCHASES_ENABLED=false` by default. Configure the reviewed central-meter destination and tariff/fees, then complete live merchant/hardware acceptance and the held-payment operator resolution workflow before broad enablement. If a resident or meter changes, the entire allocation holds; it is not silently reassigned. Receipts show the latest 100 own shares with an explicit older-record indicator; older export/pagination remains open.

This does not implement no-meter pooled custody, central remaining-balance acquisition, utility bill settlement or qualified bypass enforcement. Other remaining code and launch inputs are in `docs/REMAINING-IMPLEMENTATION.md` and the 224-item register. The product is not yet at environment-only readiness.

## Screens not changed

This follow-up changes `/billing` and shared alert metadata/action hints. Subscription changes are documented in the two earlier billing verification files. All other routes retain the approved UI because these checkpoints implement financial flows, not a global visual redesign. No investor-demo redesign or new fabricated device state was introduced. The full route inventory remains in `docs/implementation/ROUTE-INVENTORY.md`.

## All files changed across this implementation batch

This combined list includes the checkout/lifecycle, recovery/history and joint-purchase checkpoints since `60013c4`:

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/alert_experience.py`
- `apps/api/app/business_rules.py`
- `apps/api/app/joint_purchase.py`
- `apps/api/app/live_auth.py`
- `apps/api/app/live_payments.py`
- `apps/api/app/platform_billing.py`
- `apps/api/app/subscription_quotes.py`
- `apps/api/app/work.py`
- `apps/api/tests/test_api.py`
- `apps/api/tests/test_joint_purchase.py`
- `apps/api/tests/test_platform_billing.py`
- `apps/web/app/billing/page.tsx`
- `apps/web/app/settings/page.tsx`
- `apps/web/app/settings/subscription/page.tsx`
- `apps/web/components/JointPurchaseAllocation.tsx`
- `apps/web/components/RecordWorkspace.tsx`
- `apps/web/lib/experience-actions.ts`
- `apps/web/lib/experience-events.ts`
- `apps/web/tests/joint-purchase.spec.ts`
- `apps/web/tests/platform-billing.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/053_platform_subscription_lifecycle.sql`
- `database/migrations/054_platform_reconciliation_cursor.sql`
- `database/migrations/055_joint_purchase_allocations.sql`
- `docs/API-RUNTIME.md`
- `docs/BUILD_STATUS.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `docs/verification/2026-12-03-platform-billing.md`
- `docs/verification/2026-12-03-platform-reconciliation.md`
- `services/worker/platform_billing.py`
- `tools/browser_qa.py`
- `tools/check_config.py`
- `tools/export_runtime_contract.py`
- `tools/tests/test_platform_billing_config.py`
- `docs/verification/2026-12-03-joint-purchase.md`
