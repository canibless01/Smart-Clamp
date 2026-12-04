# Real accounts, production target, and deployment — 4 December 2026

Production ESP32 devices remain the main target; NodeMCU is an additional bench profile. Neither successful compilation nor migrated SQL is physical acceptance. Production sensing/actuation adapters in main.cpp remain unfinished. Do not deploy unqualified protection or claim environmental variables alone finish the complete hardware product.

## Deploy real signup without enabling unfinished hardware

Build the Railway API using repository-root context and `apps/api/Dockerfile`. Keep its Gunicorn command; it reads Railway's PORT. Configure a reachable HTTPS backend. Required private API variables:

| Variable | Value/source |
|---|---|
| DATABASE_URL | Supabase PostgreSQL connection string; verify deployed TLS and network access |
| SUPABASE_URL | https://fmjzskjkvdbffwkiujnu.supabase.co |
| SUPABASE_ANON_KEY | Project anonymous/publishable-compatible key accepted by the Auth API |
| APP_ORIGIN | Actual stable HTTPS frontend origin, no path |
| CORS_ORIGINS | Allowed frontend origin(s), comma separated |
| LEGAL_TERMS_VERSION | Published approved terms version |
| LEGAL_PRIVACY_VERSION | Published approved privacy version |
| AUTH_RATE_LIMIT_SECRET | Strong random server secret; preserve across replicas |

Vercel web variables: `NEXT_PUBLIC_API_BASE=/api/v1`, `API_PROXY_TARGET=https://YOUR-RAILWAY-API-HOST` (no `/api/v1` suffix), and `SITE_URL=https://YOUR-FRONTEND-HOST`. Redeploy after changing the proxy target. No database password, service-role key, device key or merchant secret belongs in NEXT_PUBLIC variables.

Run `python tools/check_config.py --profile auth --database` from a dependency-equipped checkout with the private environment loaded. Health `/api/v1/health` must reach the app and verify its migration state; a Vercel sign-in redirect is not an application health result. Test authenticated `/api/v1/users/me/context` after signup.

Supabase Auth: set Site URL to the actual frontend, approve intended callback redirects, configure custom SMTP. Signup confirmation and password recovery use code-entry screens: ensure confirmation and reset-password email templates contain `{{ .Token }}`. Enable Google and phone only after their provider configuration is complete. Google provider callback is Supabase's `/auth/v1/callback`; the app callback is `/auth/callback?flow_id=…`. Keep email confirmation enabled.

Payments, SMS, push, reporting keys, device key encryption and workers have additional inputs documented in `docs/LAUNCH-INPUTS.md`; an Auth pilot is not their acceptance. Run electricity worker `python /app/services/worker/worker.py` separately when configured. Enable recurring billing only with its separately configured worker and provider.

## First administrator

1. Create your own real account, verify email, complete the profile.
2. Obtain its exact Auth user UUID from Supabase.
3. In the trusted API environment, run `python tools/bootstrap_first_admin.py --user-id YOUR-UUID` (dry run).
4. Run the same command with `--apply`. It refuses if an administrator already exists and records an audit event.
5. Sign in again, open `/ops/staff`, search an existing completed account, choose its role, supply a reason and confirm. Sensitive role changes require a sign-in within five minutes. The last administrator cannot be removed.

A role alone does not create utility-organization scope, installer hardware qualification or financial approval. Never put bootstrap credentials in browser code.

## Device connection instead of Blynk

Factory provisioning creates a unique device identity, one-time customer claim code and separate signing keys. A private configuration contains the actual API origin, trusted TLS CA, board/profile and Wi-Fi (or the eventual qualified modem settings). The customer enters the claim code after signing in; this links ownership, not a public control password. Telemetry goes ESP → signed HTTPS → API → stored readings → authenticated UI. Commands go UI → authorized API → signed device poll response → actual driver → signed receipt. Confirmed relay state requires genuine feedback; a GPIO write is not proof that contacts moved.

Named channels replace virtual pins: current_ma/current_a, voltage_mv/voltage_v, relay command and observed relay state. They are not GPIO numbers. Hardware determines which channels exist. ZMCT103C and SCT-013 measure current; ZMPT101B is a voltage sensor. A current-only prototype cannot report measured voltage, real power or energy from this sensor alone.

The new `prototype_nodemcu` PlatformIO target uses the supplied A0/D1 wiring. Its safe default disables sensing until ADC input compatibility is verified; calibrated amperage requires a measured conversion factor. NodeMCU variants have different A0 voltage limits: this is what “ADC output range” means. The prototype has no auxiliary relay feedback; it cannot truthfully confirm physical ON/OFF. Its optional bounded bench pulse requires explicit low-voltage/no-load configuration and does not enable household switching. ESP32 production targets use the common protocol but still need their physical HAL integration and bench qualification. Wi-Fi password is not the only factory setting; customers should not manually edit device signing keys.

## Installation limits and user controls

`/ops/settings` exposes advisory bands, not a commissioned physical protection console. Qualified devices have automation/budget paths. A complete installer commissioning/physical-limit workflow remains implementation work. Do not present advisory settings as firmware enforcement. Installation limits must stay within the real CT, wiring and switching ratings. Residents can adjust alert preferences and approved schedules/budgets; arbitrary increases to hardware safety limits must not be allowed. Low current often means an idle load, not a supply outage.

Routine confirmations now offer Dismiss. Warning/danger alerts retain Acknowledge and “Remind me in 15 min”: acknowledge means reviewed, snooze delays reminders; neither clears a physical fault or turns power back on.

## Other-chat live findings supplied by owner

122 application tables with RLS, 42 enabled expected triggers, 615 validated constraints and 202 valid unique indexes were reported. Browser own-row tests and sequence privilege checks passed. These are owner-supplied catalog results, not a new live receipt from this chat. The reported future-sequence default grants from supabase_admin still need targeted review. SMTP, Google/phone setup, Site URL/redirect configuration, deployed TLS, workers and real sign-in/provider tests remain unverified. No migration was added by this UI/admin/prototype checkpoint; reconcile all current migration hashes rather than inferring migration completeness from table counts.

## Commissioning handshake update

The signed poll time response now includes `measurements_authorized`, derived from the stored commissioned/qualified state. The NodeMCU requires a verified affirmative response less than 60 seconds old and a calibrated sample less than 1.5 seconds old before publishing telemetry. Missing, expired or negative authorization leaves heartbeats/diagnostics available without converting them into accepted meter readings. This avoids generating premature telemetry that would block the durable upload queue. It does not grant commissioning or bypass server-side checks. Previously queued readings are not silently deleted if qualification is later revoked.
