# Guidance reference validation and phased handoff — 5 December 2026

## Starting point

The Arena working branch was based on 08a6512; remote `ui-revamp` HEAD was verified as 95dfbdd510c4458f38bf927c6a52f27c587695e3, a descendant of that base. The working branch was fast-forwarded to that checkpoint; `ui-revamp` was not modified. Existing register counts remain 66 Built, 85 Partial, 1 Stub and 36 Missing in launch scope, plus 36 deferred. This is not a new launch requirement completion.

## Batch 1: G08 optional guidance validation hardening

Malformed URL authorities previously raised `ValueError` in Python's URL parser rather than the domain error expected by the inventory's optional-guidance fallback. A malformed configured catalogue could therefore result in an unhandled error rather than preserving access to the manual inventory. Validation now converts malformed IPv6/authority and port errors to `invalid_rule`, and rejects backslashes and DEL in links to avoid ambiguous references. It retains valid HTTPS and optional empty references; it does not verify the destination, endorse external content or prove a host is public. Reviewed manufacturer/installer guidance remains an owner approval and live acceptance item.

Changed files: `apps/api/app/appliance_model.py`, `apps/api/tests/test_appliance_guidance_validation.py`, `tools/tests/test_check_config.py`, this handoff. No UI or pitch screen changed. No migration, environment key or business value was added. Existing migrations through 057 and their expected hash manifest are unchanged; no remote migration history/checksum comparison or application was performed, and live status remains unverified.

Local evidence: three standalone API validation tests cover malformed and valid URLs and both stored and environment configuration; tools tests include configuration validation without echoing the malformed value. `tools/verify.sh` passed source/OpenAPI/contract checks and seven native suites, but its final crypto compilation failed because this sandbox lacks `openssl/hmac.h`. No full database/API suite, browser, provider, deployed or physical tests were run in this batch. Earlier checkpoint results are historical, not repeated here.

## Subsequent phases (still open)

1. Audit current-authority and feature-flag enforcement, unsupported/stale/unknown data, and responsive journeys; fix and verify in bounded batches.
2. Complete source-qualified shared-meter and pooled settlement only with agreed accounting, privacy and evidence rules; preserve financial audit history.
3. Finish payment and subscription uncertain-outcome, refund and reconciliation workflows with provider-specific acceptance; never introduce electricity credit or relay changes for subscriptions.
4. Complete qualified commissioning, control, OTA and physical adapters after exact hardware/BOM, feedback and calibration details are confirmed; preserve signed receipts and independent restriction reasons.
5. Complete remaining role workflows, notifications, reports and safe isolated review provisioning; keep deferred programmes and utilities unavailable.
6. Reconcile register/evidence after each feature, then independently compare live migration history and hashes and prepare a reviewed consolidated SQL bundle before any authorized application. Perform provider, real-account and physical acceptance separately. Do not publish the site without authorization.

Unchanged boundaries: supplied credentials or settings alone do not finish missing software or qualify hardware. Production CT/output rating, relay/driver/contact feedback and modem selections remain unconfirmed; no wiring or calibration has been inferred. See the existing launch inputs, configuration inventory, firmware instructions and SQL catch-up for the full handoff.
