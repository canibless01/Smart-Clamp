# Sessions and API packaging — 2 December 2026

Own-account session inventory and provider-backed sign-out of other refresh sessions are implemented. Current-session refresh remains usable; already issued access tokens may remain valid until expiry. No new migration was required.

Verified in isolated local PostgreSQL/GoTrue, not the live Supabase project:

- Full API suite: 101 tests, 100 passed and one SMTP-only skip, both in the workspace and in the freshly built API image. The container test harness mounts tests and auxiliary source tools read-only; application code and dependencies come from the image.
- Five browser checks passed: session revocation, refresh and homeowner layouts at 390, 768 and 1440 pixels. Production Next.js build and native/contract checks passed.
- Fresh Docker dependency installation and `pip check` passed after correcting the incompatible cryptography pin. Required alert/datastream catalogs load inside the image. Missing runtime database configuration produces an unavailable health response rather than readiness.
- Two serving-configuration tests passed. Real Gunicorn smoke opened two authenticated live streams while completing concurrent login and health requests. Access-log checks found request IDs and no capability URL marker or bearer token.

The first container-wide test invocation used a test mount that broke repository-relative test paths; rerunning with the expected directory layout passed.

This verifies local packaging and concurrency behavior, not production capacity, external SMTP, provider delivery, live Auth configuration or physical hardware. No external SQL, live accounts, payments or manual publication were performed. Shared-credit settlement, recurring billing and other open register items remain unfinished.
