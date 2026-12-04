# Complete private financial history — 4 December 2026 (Africa/Lagos)

Closed the prior latest-100 history limit: own shared receipts and accessible allocation reviews now have stable keyset pagination. The complete private CSV export supports electricity payments, platform subscription charges and gifted shares separately. Exact mWh/kobo and persisted states are retained; unknown delivery/payment facts stay blank. Formula-like user text is escaped for spreadsheet safety. Customer/card credentials, status tokens, full meter numbers and other people’s records are excluded. CSV is not native XLSX/PDF, a tax invoice or evidence of physical room power/meter balance.

## Verification

- Full isolated API: **147 tests; 146 passed, one dedicated SMTP class skipped**.
- Five new financial-history tests cover private/non-overlapping pages, an actual isolated provider-backed new purchase arriving between pages, current review access, formula safety, blank unknowns, verified platform export and 1,005-row complete exports across database pages.
- Production Next build passed. Tools: 13 tests, 11 passed, two credential-dependent remote-management skips.
- Browser journey passed: actual isolated Auth/API/PostgreSQL, 105 receipt rows and 104 review rows, older/newer navigation, real downloaded UTF-8/BOM CSV, exact row count, formula protection and 390/768/1440 no-overflow checks.
- Archive-volume rows were explicitly controlled SQL QA fixtures derived from one real isolated provider-fixture purchase; they did not create live merchant charges or fund extra wallets. They are test data, not real usage/payment evidence or investor fixtures.
- API contract regenerated: 183 operations. No new dependency, SQL migration, environment variable or provider. Local migrations remain through 056. No external Supabase mutation or manual publication.

## Screens and remaining limits

Wallet, shared-purchase receipt history, allocation-review listing and platform-payment history expose the appropriate controls. Other pages and the approved visual design remain unchanged because this checkpoint concerns financial archives. Native PDF/XLSX artifacts, receipt delivery, provider refunds/chargebacks, no-consent adjudication, no-meter settlement, auto-recharge and hardware qualification still remain. This is not a declaration of environment-only readiness.

## Changed files

- `apps/api/app/__init__.py`
- `apps/api/app/billing_history.py`
- `apps/api/app/joint_purchase.py`
- `apps/api/app/joint_review.py`
- `apps/api/tests/test_billing_history.py`
- `apps/web/app/billing/page.tsx`
- `apps/web/app/billing/reviews/page.tsx`
- `apps/web/app/settings/subscription/page.tsx`
- `apps/web/components/BillingExportButton.tsx`
- `apps/web/components/JointPurchaseAllocation.tsx`
- `apps/web/tests/billing-history.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/API-RUNTIME.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/implementation/complete-register.json`
- `tools/browser_qa.py`
- `tools/export_runtime_contract.py`
- `docs/verification/2026-12-04-financial-history.md`
