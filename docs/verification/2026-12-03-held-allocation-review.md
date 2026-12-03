# Held new-vend allocation resolution — 3 December 2026 (Africa/Lagos)

Implemented the recoverable held-purchase journey: genuine payer attestation is retained after failed credit allocation rolls back, finance claims and proposes a revised allocation, every original/new/prior affected account decides for itself, and an independent reviewer releases only exact verified new-purchase units after a final current-scope check. A decline, stale proposal, missing consent, changed resident/meter/amount or self-interest prevents release. Old balances/issued allowances never move. Original participants remain parties even after moving out; no user can consent for another. Review assignment can be released or reassigned by a current administrator; financial consent remains unchanged.

## Validation

- Full isolated API: **142 tests; 141 passed, one dedicated SMTP class skipped**.
- Four focused held-review cases passed: durable private review and unanimous release, late scope change, declined/superseded proposals, and finance self-interest rejection. Native repeated meter-entry confirmation returns the already-committed result without duplicate credit.
- Production Next build passed. Final copy clarification also passed TypeScript. Tool suite: 13 tests, 11 passed, two remote-management skips.
- Actual four-account browser journey passed against isolated Auth/API/PostgreSQL and test-only provider HTTP: finance navigation → claim → proposal → three independent participant agreements → explicit reviewed release. Consumer and finance views fit 390/768/1440 widths. No success was timer-confirmed and no real merchant charge/device operation occurred.
- SQL 056 applied only locally. Consolidated tracked-hash bundle through 056 generated; no external Supabase mutation or manual publication.
- Runtime contract: 182 operations; route inventory: 66 pages. Open remaining-work bullets were synchronized from the authoritative 224-item register.

## Material limits

This is not a cash refund, tax invoice or bypass of an unreachable/non-consenting party. Those cases require approved dispute/refund adjudication. Older-than-100 receipt/review history needs pagination/export. Merchant/hardware acceptance, qualified production adapters, no-meter settlement, recurring billing refunds and auto-recharge still remain. Shared-purchase flag remains off by default. The site is not at environment-only readiness.

## Screen coverage

Added `/billing/reviews` and `/billing/reviews/[id]`. Wallet and payment receipt have direct links; payment references use the shared truncate/copy control. Finance navigation and recorded notice actions expose the workflow. Shared receipts retain payer-attestation wording for reviewed releases. Other routes and the investor demo retain the approved UI because they are outside this financial exception flow; no global redesign was performed.

## Files changed

- `apps/api/app/__init__.py`
- `apps/api/app/joint_purchase.py`
- `apps/api/app/joint_review.py`
- `apps/api/app/live_payments.py`
- `apps/api/tests/test_joint_review.py`
- `apps/web/app/billing/page.tsx`
- `apps/web/app/billing/reviews/[id]/page.tsx`
- `apps/web/app/billing/reviews/page.tsx`
- `apps/web/app/payments/return/page.tsx`
- `apps/web/components/AppShell.tsx`
- `apps/web/components/JointPurchaseAllocation.tsx`
- `apps/web/lib/experience-actions.ts`
- `apps/web/tests/allocation-review.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/056_joint_allocation_reviews.sql`
- `docs/API-RUNTIME.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `tools/browser_qa.py`
- `tools/export_runtime_contract.py`
- `docs/verification/2026-12-03-held-allocation-review.md`
