# Platform billing checkpoint — 3 December 2026 (Africa/Lagos)

Implemented a separate hosted recurring-plan journey, accessible from Settings. User reviews the approved provider-backed price, gives explicit recurring consent, continues to Paystack and returns to provider verification. Duplicate callbacks/retries do not grant duplicate time. Phone-only accounts receive a direct verified-email enrollment link. Opening the provider card/cancellation page never claims cancellation; the UI displays renewal off only from the provider subscription state and retains time already paid for. A separate billing worker prevents provider billing latency from delaying electricity work.

## Evidence

- Full API integration: 130 tests, 129 passed, one dedicated SMTP class skipped. Actual isolated PostgreSQL/Auth; test-only HTTP payment provider.
- Browser: two journeys passed against the production Next build and real local Auth/API/SQL. Browser intercepted external Paystack pages with clearly labelled isolated QA pages; no genuine merchant charge occurred. Explicit test-only provider changes supply confirmation/cancellation source data. Width checks passed at 390, 768 and 1440 pixels.
- Production web build passed. Python compilation and git whitespace checks passed.
- Tools: 12 tests, 10 passed, two remote-management credential skips.
- Local schema through 053. No external Supabase migration, production account fixture, actual notification/charge, physical operation or manual site publication.

## Remaining boundaries

Feature flag defaults off. Live merchant acceptance, missed renewal-webhook recovery, refunds/chargebacks, financial operator resolution, payment-history UI, prorated mid-period upgrades and electricity auto-recharge remain unfinished. Subscription provider status cannot substitute for a verified successful payment. Platform lapse never writes an electricity balance or relay state. Other remaining features are tracked in the complete build register; this checkpoint is not an environment-only or whole-site completion claim.

## Screen coverage

Changed `/settings` (billing/reports discovery and email enrollment anchor) and `/settings/subscription` (complete checkout/return/management journey). Other screens retain the approved UI: this billing checkpoint does not warrant a global redesign. `RecordWorkspace` gains an opt-in keep-content-on-refresh behavior used only by subscriptions to preserve payment-return state. Other callers retain existing behavior. These two browser journeys are not an all-page accessibility or deployed-provider acceptance run.

## Files changed

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/live_auth.py`
- `apps/api/app/live_payments.py`
- `apps/api/app/platform_billing.py`
- `apps/api/app/subscription_quotes.py`
- `apps/api/tests/test_api.py`
- `apps/api/tests/test_platform_billing.py`
- `apps/web/app/settings/page.tsx`
- `apps/web/app/settings/subscription/page.tsx`
- `apps/web/components/RecordWorkspace.tsx`
- `apps/web/tests/platform-billing.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/053_platform_subscription_lifecycle.sql`
- `docs/BUILD_STATUS.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `services/worker/platform_billing.py`
- `tools/browser_qa.py`
- `tools/check_config.py`
- `tools/export_runtime_contract.py`
- `docs/verification/2026-12-03-platform-billing.md`
