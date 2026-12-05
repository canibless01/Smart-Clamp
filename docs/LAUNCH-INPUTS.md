# What to obtain for the electricity launch

27 November 2026. Configuration names below match the current code and `.env.example` files. Store secrets in deployment/environment settings, not chat, screenshots or Git. This is the requested input list, not a claim that the remaining feature checklist or physical hardware acceptance is finished.

## 1. Supabase and running SQL

Target: `https://fmjzskjkvdbffwkiujnu.supabase.co`, project ref `fmjzskjkvdbffwkiujnu`. No other project is authorised.

Choose one secure administration route:

- `SUPABASE_ACCESS_TOKEN`: a Supabase Management API personal access token with access to this project. The assistant can run the prepared project-specific migration tool using this token.
- Or `DATABASE_URL`: the project's privileged PostgreSQL connection URL, with database password and TLS configuration, for the repository migration runner. This credential must be able to execute schema migrations.
- Or run the checked SQL bundle in that project's SQL editor yourself, then provide the migration receipt/results for verification.

A project URL, anon/publishable key or service-role HTTP API key alone is **not** a Management API SQL credential. Service-role keys do not substitute for the database password or management access token. The project URL is already known; do not create another project.

Prepared SQL: `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`, currently through migration 056. It checks migration hashes and refuses unknown/untracked schema state. The owner reports external 001–039 execution by the connected chat with matching checksums. Development migrations 040–056 have run only in isolated QA here. The owner requested SQL catch-up on 4 December 2026: use the current handoff through 056, compare the actual live receipt, and apply only missing matching migrations. See `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md` for the exact commands.

Runtime API also needs `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `DATABASE_URL`. Configure Supabase Auth's site URL and approved redirect URLs for the actual frontend domain.

## 2. Website, API and worker hosting

- Frontend: `NEXT_PUBLIC_API_BASE` (normally `/api/v1`), server-only `API_PROXY_TARGET`, canonical `SITE_URL`.
- API: exact `APP_ORIGIN`, approved `CORS_ORIGINS`, `DATABASE_URL` and Auth values above.
- Run the durable worker as well as the API; queues do not process themselves.
- Use an HTTPS API host with streaming support. Shared live updates use authenticated SSE; keep `Cache-Control: no-store, no-transform` and avoid response buffering. Provision enough concurrent WSGI threads for live clients; a single synchronous worker is not a fleet deployment.
- Publish the final terms/privacy text and set `LEGAL_TERMS_VERSION` and `LEGAL_PRIVACY_VERSION` to those exact versions. Preview versions are not a launch configuration.

## 3. Sign-up, Google and identity messages

- Enable the intended Supabase email/password and phone Auth providers.
- For Google, create the Google OAuth client and configure its client ID/secret **inside Supabase Auth**. Google's authorised callback is the Supabase project's `/auth/v1/callback`; Supabase then returns to the website's `/auth/callback` PKCE flow. Approve the actual frontend redirect URL.
- Configure real Supabase SMTP for identity verification/recovery emails; use a verified sending domain and the provider's SMTP credentials. Resend application-email REST settings are not automatically Supabase SMTP settings.
- Configure the Supabase-supported phone Auth SMS provider. This is separate from the application's outbound account-notice SMS adapter.

## 4. Payments and vending

- Paystack: verified merchant account, settlement details, `PAYSTACK_SECRET_KEY`; configure the actual webhook. If using the modern signing mode, set `PAYSTACK_WEBHOOK_SECRET`, with `PAYSTACK_WEBHOOK_PREVIOUS_SECRET` only during rotation.
- VTPass: approved merchant access, `VTPASS_API_KEY`, `VTPASS_SECRET_KEY`; use verified service IDs in `VTPASS_ELECTRICITY_SERVICES_JSON`, or the single-service `VTPASS_ELECTRICITY_SERVICE_ID` and `VTPASS_ELECTRICITY_SERVICE_NAME`.
- Approve tariff records and the explicit fee policy: `PAYMENT_FEE_BPS`, `PAYMENT_FIXED_FEE_KOBO`, `PLATFORM_MARKUP_BPS`. Enter zero explicitly when intended. Tariffs and provider-unit reconciliation are database records, not guessed prices.
- A physical meter destination can use the implemented vending path. An unmetered utility agreement is a distinct settlement integration; a pole sensor alone does not provide utility vending authority or a centrally controlled supply wallet.
- Automatic recharge and paid subscriptions still require their code/mandate workflows on the feature checklist and provider product/mandate acceptance. Do not treat a secret key as implementation of those remaining flows or activate recurring charges without consent. The mentioned monthly price is not hard-coded as a live product.

## 5. Email and push notices

- Resend: verified sender/domain, `EMAIL_ENABLED=true`, `RESEND_API_KEY`, `RESEND_WEBHOOK_SECRET`, `EMAIL_FROM`, distinct `EMAIL_ENCRYPTION_KEY`.
- Resend application routing is capped by `RESEND_DAILY_EMAIL_LIMIT=100` and `RESEND_MONTHLY_EMAIL_LIMIT=3000`. Counts use UTC calendar boundaries. Other use of the same Resend account (including identity SMTP) must also be included in the provider capacity plan.
- OneSignal fallback email: approved/configured OneSignal email sending, `ONESIGNAL_EMAIL_ENABLED=true`, `ONESIGNAL_APP_ID`, `ONESIGNAL_REST_API_KEY`. A OneSignal account alone does not configure its email sender.
- OneSignal web push: configure the real HTTPS origin and its separate worker scope, `ONESIGNAL_PUSH_ENABLED=true`, the same app/API keys and `PUSH_ENCRYPTION_KEY`. Browser permission remains opt-in.
- Native Web Push alternative: `WEB_PUSH_ENABLED=true`, `VAPID_PRIVATE_KEY_FILE`, `VAPID_SUBJECT` and `PUSH_ENCRYPTION_KEY`.

## 6. Application SMS

The implemented account/service-notice adapter uses Africa's Talking: approved sender/account, `SMS_ENABLED=true`, `AT_USERNAME`, `AT_API_KEY`, `AT_SENDER_ID`, production `AT_SMS_URL`. Test sandbox credentials are not production service. Provider acceptance is not handset delivery. Obtain a shortcode separately before promising USSD/SMS queries; no invented shortcode is published.

## 7. Device keys, hardware and OTA

- Preserve `DEVICE_HMAC_ENCRYPTION_KEY` across deployments. Each device receives distinct telemetry and command credentials; never copy public test-vector keys into a device.
- Signed reports: private RSA signing key at `REPORT_SIGNING_KEY_FILE`.
- OTA: private RSA signing key at `OTA_SIGNING_KEY_FILE`; enable `OTA_ENABLED` only after the configured hardware, partitions, rollback and recovery are qualified. Devices need the matching public-key trust anchor and approved firmware/cohort metadata.
- Provision each device's identity, profile/capabilities, signing epochs, server HTTPS origin, trusted CA, network settings and topology. Wi-Fi credentials, modem APN/SIM details, gateway peers and RS485 addresses belong to secure device provisioning, not `NEXT_PUBLIC_*` settings.
- Record actual sensor calibration, fitted relay/feedback, circuit/actuator ratings and installation-specific voltage/current limits. Voltage and current are different measurements; commercial current limits are not domestic defaults. Display-only advisory settings do not silently change physical protection.
- **Current firmware limitation:** the commissioning agent and portable protocol/control libraries exist, but the Arduino application does not yet instantiate all production metrology, actuator, GSM and local-link HALs. Flashing the present commissioning build does not automatically produce a working mains monitor/relay. Completing that code and physical qualification remains on the checklist.

## 8. Optional advisory settings currently consumed

`VOLTAGE_WARNING_LOW_MV`, `VOLTAGE_WARNING_HIGH_MV`, `CURRENT_WARNING_LOW_MA`, `CURRENT_WARNING_HIGH_MA`, `LOW_CREDIT_WARNING_MWH`. A signed per-device channel manifest's advisory band takes precedence over global display defaults. These are advisories, not certified protection or a remote override permission.

## 9. Launch scope

Electricity is the launch scope. Water/gas and other unsupported utilities remain unavailable behind feature gates. Utility/NEPA data requires the named organisation's reviewed device scopes and staff memberships; no public theft accusation or audible community tamper alarm is part of the workflow.

`SUPPLY_PRESENT_MIN_MV=50000` configures sampled supply-presence analytics only (default 50 V). It does not change installation protection or override limits.

## 10. Audited business values

`/ops/settings` lets an internal superadmin publish validated effective versions, with read-only history for ops/engineering. Approve electricity markup and fee rules (`payments.*`), optional monthly subscription prices/discounts/grace (`billing.*`), report link lifetime and selected rollout flags. Device → building → organisation → region → global overrides precede environment fallbacks. Unconfirmed monetary values remain unset. Publishing a subscription price does not enable the unfinished subscription checkout; enabling rollout does not grant hardware, tenancy or physical acceptance. Advisory voltage/current bands remain separate from installation protection.

Optional fallbacks are `BILLING_PLAN_PRICES_JSON`, `BILLING_DISCOUNT_BPS_JSON`, `BILLING_GRACE_DAYS`, `REPORT_SHARE_DAYS`, `VOLTAGE_ADVISORY_BAND_JSON`, `CURRENT_ADVISORY_BAND_JSON`. Use integer kobo/basis points and mV/mA respectively, not guessed live prices. Secrets remain environment-only.

## 11. Check sign-in wiring separately from hardware and paid features

For the API identity path, supply `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `APP_ORIGIN`, `LEGAL_TERMS_VERSION` and `LEGAL_PRIVACY_VERSION`. These are server/deployment inputs; keep database credentials out of browser/public variables. The current schema must be applied, including the business-rule tables used by signup role discovery.

Run `.venv/bin/python tools/check_config.py --profile auth --database` to validate formats and read-only migration checksums without requiring payment, device-encryption, report-signing or OTA credentials merely to assess sign-in. The default `--profile full` retains the wider launch checks. Neither profile proves provider delivery or user sign-in on the deployed site.

The frontend also needs a running API host. Set server-only `API_PROXY_TARGET` to it, with `NEXT_PUBLIC_API_BASE=/api/v1`, or use the documented absolute API/CORS setup. Next.js rewrites and public variables require a frontend rebuild after changing them. Supabase Auth must enable the intended providers, SMTP/SMS, Site URL and approved callbacks. Google credentials belong in Supabase Auth. Applying SQL alone does not host the API, configure providers or connect the frontend. The worker is additionally required for background payment/notification processing.

## 12. Account session metadata

The API reads only the authenticated user’s rows from managed `auth.sessions`; the backend database role needs read access to that metadata. Never grant Auth-table reads to browser `anon`/`authenticated` roles. Refresh-session revocation goes through GoTrue (`logout?scope=others`), not SQL deletes. Already-issued access tokens may remain usable until expiry. Client descriptions are reported metadata and do not establish physical device identity. No new migration is needed for this feature.

## 13. API serving capacity

The API image includes its datastream and alert catalogs. Gunicorn uses threaded workers so bounded live streams do not serialize all sign-ins and ordinary requests. Optional settings: `GUNICORN_WORKERS` (default 2, range 1–32), `GUNICORN_THREADS` (default 8, range 2–128), `GUNICORN_TIMEOUT` (default 60 seconds, range 30–300), and `PORT` (default 5000). Size these for actual host resources and measured concurrent streams; defaults are not a fleet capacity guarantee. Access logs contain request ID, method, status and duration, without raw paths, queries or tokens. Configure equivalent redaction at the external proxy/hosting layer.

## 14. Shared authentication throttles

Migration 047 adds backend-only rate buckets. Set `AUTH_RATE_LIMIT_SECRET` to a unique random value of 32–512 characters (for example, securely generate 32 random bytes encoded as hex), shared across API instances. Never expose it as a public frontend variable. Missing/invalid security configuration makes Auth entry points unavailable; it does not create an in-memory success fallback. Rotating this secret resets effective buckets.

Limits count attempts per fixed UTC minute, including rejected credentials, and commit before calling Auth. Defaults (network/contact): login 30/10, signup 10/5, verification 30/10, recovery 10/5; refresh 120, OAuth 30, other account mutations 30, and Auth GET requests 120 are network-only. Overrides use `AUTH_RATE_<GROUP>_NETWORK` and, where supported, `_CONTACT`, integer 1–10000. Groups are `LOGIN`, `SIGNUP`, `VERIFY`, `RECOVERY`, `REFRESH`, `OAUTH`, `ACCOUNT`, `READ`. Logout is exempt. IPv6 network counting groups /64 addresses. Fixed windows permit bursts across a minute boundary; these are application controls, not DDoS capacity guarantees. Supabase's own limits still apply.

The API persists HMAC bucket identifiers, counters and expiry times, never raw contacts, IPs, passwords or tokens. Expired buckets are eligible for bounded cleanup on subsequent authentication traffic. Responses include HTTP 429, `Retry-After` and `retry_after_seconds` when the retry interval is known. Provider throttles remain 429 and do not invalidate a retained refresh session.

`TRUSTED_PROXY_HOPS=0` ignores forwarded IP headers. Set 1 or 2 only when the actual trusted ingress strips/rebuilds `X-Forwarded-For` and direct API access is blocked; specify the exact trusted hop count. Do not trust arbitrary caller headers. Without ingress configuration, proxied users share the proxy's network allowance. Verify actual client attribution and limits on the deployed path. This setting does not trust forwarded hosts or schemes.

## 15. Private monthly measurement summaries

Migration 048 adds backend-only schedules and issue history, plus caller-privilege triggers that pause opt-in on device ownership/location or residence changes. Use the same API/worker `DATABASE_URL` and private `REPORT_SIGNING_KEY_FILE` (RSA at least 3072 bits). The durable worker must actually run. Optional `REPORT_SCHEDULER_BATCH_SIZE` defaults to 5 (1–100), `REPORT_SCHEDULER_TICK_SECONDS` to 60 (1–3600). A failed generation retains its period and retries after five minutes; queue capacity and host resources require measurement.

Users explicitly opt in per authorised device at `/reports`. The first period starts at actual opt-in and is labelled partial; later periods follow Lagos calendar months. Report generation never claims an email was delivered or a physical action occurred. Reports are private, with public sharing disabled; an in-app completion record is durable. Optional email/push follows existing separate preferences, provider configuration, quotas and delivery receipts. Exact measurements remain separately paged; a summary CSV contains aggregate fields and unknown consumption is blank with `unavailable` status. Legacy global enable requests now direct callers to per-device opt-in; global disable stops current schedules without deleting issued reports.

## 16. Payment-event data minimisation

Migrations 049–050 remove unnecessary successful-Paystack-event payload fields from existing rows and enforce a database allowlist on future inserts/updates, including older application writers. Original `body_hash` values, payment/ledger records, deduplication and financial state remain intact. Only the event reference and constrained amount/currency/status facts are retained. Reusable card-authorisation codes, customer contact objects and arbitrary nested provider fields are not needed by the existing electricity checkout and are not stored. This row-level cleanup does not erase prior backups or external logs. No extra environment secret is required for this change.

All 50 migrations have been applied/replayed with matching hashes on a fresh isolated local PostgreSQL/Auth stack. That is not a live Supabase receipt; compare the connected chat’s current receipt before any final external apply.

## 17. Subscription review groundwork — not paid checkout

`PAYSTACK_SUBSCRIPTION_PLANS_JSON` maps tier (`basic`, `basic_pro`, `pro`) and cadence (`monthly`, `quarterly`, `yearly`) to actual `PLN_…` codes. Codes must match approved global prices and provider currency/interval. Quarterly/yearly prices apply approved discounts, rounded half-up to kobo. Grace policy must be explicitly configured. Optional `BILLING_QUOTE_TTL_SECONDS` defaults to 900 (60–1800) and `BILLING_QUOTE_ATTEMPTS_PER_MINUTE` to 10 (1–60). No SQL connection is held while reading the provider plan. Failed provider attempts count toward the per-account limit.

Migrations 051–052 add private immutable review quotes. With migration 053, availability also requires the explicit `PLATFORM_SUBSCRIPTIONS_ENABLED=true` operator flag; it defaults off. Review quotes alone do not charge or activate a plan.


## 18. Hosted recurring platform billing

Apply 053–054 with the consolidated reviewed migration bundle, then configure `APP_ORIGIN` to the canonical HTTPS frontend, `PAYSTACK_SECRET_KEY`, the existing signed Paystack webhook, approved price/discount/grace settings and `PAYSTACK_SUBSCRIPTION_PLANS_JSON`. Account email must be verified by Supabase Auth. No card authorization code or provider email token is retained. Checkout and the hosted management page use Paystack; runtime egress is required.

Run a **separate process**, using the same private API configuration: `.venv/bin/python services/worker/platform_billing.py`. Do not replace the electricity worker. `PLATFORM_BILLING_BATCH_SIZE` defaults to 5 (1–100), `PLATFORM_BILLING_TICK_SECONDS` to 30 (1–300). The worker retries uncertain initial payments and queued signed events, checks provider subscription state and applies calendar paid periods exactly once per verified reference. A provider status alone never creates paid time. Paid/grace access is also checked on authenticated requests, so an unavailable worker cannot retain expired access indefinitely. No platform payment alters electricity wallets or relay state.

Enable the flag only after merchant sandbox acceptance and operational review. This checkpoint does **not** finish refunds/chargebacks, operator financial resolution, prorated mid-period upgrades or electricity auto-recharge mandates. Changing plans is explicitly blocked until the paid period ends and provider renewal is off. Opening the management URL does not cancel renewal: check the provider state after returning. Unknown initialization retains the same intent and does not automatically create another charge. Provider plan/status compatibility and actual cancellation must still be tested with the configured merchant.

Migration 054 adds a durable per-account reconciliation page/window. Each worker visit reads at most five historical customer transactions, verifies each unrecorded candidate individually and checks the contracted plan/customer/amount and original checkout boundary. Full historical scans repeat so delayed provider success can be recovered; duplicate verified references cannot add time twice. Provider list pages are discovery, never payment evidence. The worker leases each account, retains a failed page for retry and resets its scan after a complete cycle or contract change. Monitor last provider check, queued/error receipts and merchant API limits; historical scans are intentionally separate from the electricity worker. The billing page exposes private paged verified charges, preserving unknown provider payment dates as unknown. It is not a tax invoice or refund confirmation.

## 19. Optional sharing of one new shared-meter purchase

Migration 055 enables immutable pre-checkout allocation contracts and beneficiary receipts. `SHARED_PURCHASES_ENABLED` defaults to `false`; enable only for a reviewed shared-meter pilot with a configured central payment destination, occupied-room authority and approved tariff/fee settings. No new provider or worker is required: use the existing electricity payment/vending worker and physical-token entry attestation. Feature pause blocks new allocated checkouts; already started payments remain reconcilable.

On Wallet, obtain a quote, optionally share equally or choose percentages, and explicitly agree that all selected shares are gifts paid by the payer. The total must be exactly 100%; at least two rooms share the new purchase. The plan is frozen before gateway initialization and belongs to that payer. Other residents’ balances, contacts, payment tokens and control rights are not exposed. Landlords cannot spend an occupied tenant’s room credit.

Only actual provider-returned delivered units are distributed, after the existing meter-entry confirmation. Largest-remainder rounding conserves every mWh and kobo. Each recipient gets an attributable funding lot and a private receipt; signed prepaid allowances subsequently use only that device’s actual funded lots. This is not a transfer of old balances or already-issued offline allowances. No room relay state is claimed or changed by credit release; other protection/manual reasons remain. The meter-entry source is explicitly an attestation, not a remote meter-balance reading.

If a resident, room or linked meter changes, the whole allocation is held rather than silently redirected. Migration 056 implements consented finance reallocation for held funds. Refunds, no-consent adjudication and live acceptance remain separate; do not enable broadly before those operational decisions and acceptance. The receipt view loads 100 own shares per stable page and can export the complete own-account history as CSV. No-meter pooled custody, central remaining-balance adapters, utility bill settlement and qualified bypass enforcement remain separate work; enabling this flag does not implement them.

## 20. Held shared-purchase resolution

Migration 056 requires no additional secret or provider. After a genuine payer meter-entry attestation fails safe allocation checks, its credit transaction rolls back and a separate durable review is recorded. This does not turn the attestation into a remote meter reading. Native payment-state idempotency prevents repeated entry confirmation from granting duplicate credit.

Users find their reviews from Wallet, the payment receipt or recorded in-app notices at `/billing/reviews`; finance reviewers have a direct Held allocations navigation item. Only the payer, original/new/prior affected participants and current finance/superadmin roles can read a case. Participants see only their own original/proposed credit. A current independent finance reviewer must claim the case, publish immutable exact shares on the original meter, then wait for every affected account to decide for itself. Fresh proposals require fresh consent and retain all previous affected parties. A decline blocks release; there is no administrator bypass for missing agreement. Assignment can be released or reassigned by a current administrator without altering consent or money.

Final release rechecks verified payment/delivery, the recorded meter-entry attestation, the exact current proposal and every agreement, current room/resident/device/meter identity, unchanged actual units/value and source reservation. It atomically releases only this previously-unreleased new vend into attributable lots/receipts; no old allowance, cash refund or relay state is changed. A stale assignment, changed room or amount stops release. Qualified device policy synchronization and actual feedback remain separate acceptance work.

Unreachable or non-consenting parties require an approved external dispute/refund/adjudication policy; this software does not silently confiscate their agreed share or invent a refund. Complete receipt/review pagination and own-account CSV export are implemented (section 21). The electricity-launch feature flag stays off by default pending merchant/hardware acceptance and reviewed operational policy.

## 21. Complete private financial history

No new SQL, environment variable, provider or worker is required. `/users/me/shared-purchase-receipts?before=…` and `/billing/allocation-reviews?before=…` now return stable keyset pages; the old `more_available` compatibility field remains alongside `next_cursor`. Every page rechecks financial ownership or current review authority. A cursor from another account returns not found. Immutable archived receipts remain visible to their own beneficiary after a room change; they grant no current room control or access to another resident’s data.

`/users/me/billing-export.csv?kind=electricity|platform|shared` exports only the authenticated account’s own records. Electricity purchases, platform subscription charges and gifted shares remain separate. The API emits UTF-8 CSV with a BOM for spreadsheet compatibility, exact integer mWh/kobo, blank unknown facts and formula-safe text. Customer contacts, reusable card details, status tokens and full meter numbers are excluded. Private/no-store response headers apply. This is not native XLSX/PDF, a tax invoice, a refund confirmation or a physical meter-balance reading.

Exports read up to 1,000 rows per database visit and release the transaction before yielding bytes. They do not silently stop at the UI page limit. Wallet/payment history, shared receipts and platform billing provide authenticated download buttons using the existing session-refresh behavior; no access tokens are put in URLs.

## Optional schedule templates

Administrators can configure `automation.schedule_templates` in Business settings using the structured day/time editor. Optional fallback `AUTOMATION_SCHEDULE_TEMPLATES_JSON` is checked by tools/check_config.py. An unset catalogue stays empty; no template is automatically applied. Qualified device execution and signed receipts remain required independently.

## Manual appliance inventory and guidance (5 December 2026)

Users manage their own records at `/settings/appliances`, discovered from Settings and electrical-event actions. Optional ratings and sensitivity stay unknown until entered; this is not measured appliance attribution. Records use version-checked existing account preferences. No new SQL beyond057.

Administrators publish `appliances.guidance_rules` globally from Business settings using structured fields. Optional fallback `APPLIANCE_GUIDANCE_JSON` is validated by tools/check_config.py; unset means an empty catalogue. Each rule has unique `id`, recognized `event_type`, `category` (or `all`), `title`, one to eight `steps` and optional credential-free HTTPS `source_url`. Up to24 rules are supported. Publish reviewed manufacturer/installer content before promising appliance-specific advice. The API exposes supported categories/topics to the editor. Checklists are local acknowledgements only; they never clear protection, confirm present faults or send relay actions.
