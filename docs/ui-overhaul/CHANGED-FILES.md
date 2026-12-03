# Changed files

Current follow-up checkpoint against pushed commit f94a51e. Includes removal of rejected experimental UI. Screen-specific retention reasons are in SCREEN-COVERAGE.md.

- `.github/workflows/verify.yml`
- `apps/api/app/__init__.py`
- `apps/api/app/communications.py`
- `apps/api/app/datastreams.py`
- `apps/api/app/device_experience.py`
- `apps/api/app/live_auth.py`
- `apps/api/app/live_devices.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/live_stream.py`
- `apps/api/app/work.py`
- `apps/api/tests/test_alert_experience.py`
- `apps/web/app/alerts/page.tsx`
- `apps/web/app/billing/page.tsx`
- `apps/web/app/communications/page.tsx`
- `apps/web/app/control/page.tsx`
- `apps/web/app/dashboard/landlord/page.tsx`
- `apps/web/app/design-tokens.css`
- `apps/web/app/experience.css`
- `apps/web/app/globals.css`
- `apps/web/app/history/page.tsx`
- `apps/web/app/layout.tsx`
- `apps/web/app/manifest.ts`
- `apps/web/app/ops/page.tsx`
- `apps/web/app/page.tsx`
- `apps/web/app/pwa-icons/[size]/route.tsx`
- `apps/web/app/support/page.tsx`
- `apps/web/app/terms/page.tsx`
- `apps/web/app/utilities/page.tsx`
- `apps/web/components/AppShell.tsx`
- `apps/web/components/BuildingInstruments.tsx`
- `apps/web/components/DashboardGrid.tsx`
- `apps/web/components/EnergyInstruments.tsx`
- `apps/web/components/ExperienceProvider.tsx`
- `apps/web/components/HomeInstrumentPanel.tsx`
- `apps/web/components/Icon.tsx`
- `apps/web/components/InstrumentDrawer.tsx`
- `apps/web/components/InvestorDemo.tsx`
- `apps/web/components/MeasurementInstruments.tsx`
- `apps/web/components/MeasurementReport.tsx`
- `apps/web/components/OverviewDashboard.tsx`
- `apps/web/components/PowerControlPanel.tsx`
- `apps/web/components/PublicInstrument.tsx`
- `apps/web/components/PublicShell.tsx`
- `apps/web/components/PwaControls.tsx`
- `apps/web/components/RecordWorkspace.tsx`
- `apps/web/components/ShortId.tsx`
- `apps/web/components/StaffAlertQueue.tsx`
- `apps/web/components/WalletCard.tsx`
- `apps/web/components/WorkspaceInstrument.tsx`
- `apps/web/components/WorkspaceLiveProvider.tsx`
- `apps/web/components/useWorkspaceSession.ts`
- `apps/web/data/catalogue.ts`
- `apps/web/lib/design-tokens.ts`
- `apps/web/package.json`
- `apps/web/public/design-tokens.css`
- `apps/web/public/offline.html`
- `apps/web/public/sw.js`
- `apps/web/scripts/design-lint.mjs`
- `apps/web/scripts/export-design-tokens.mjs`
- `apps/web/tests/communications.spec.ts`
- `apps/web/tests/instrument-quality.spec.ts`
- `apps/web/tests/instrument-system.spec.ts`
- `apps/web/tests/investor-demo.spec.ts`
- `apps/web/tests/pwa.spec.ts`
- `apps/web/tests/redesign.spec.ts`
- `apps/web/tests/session.spec.ts`
- `apps/web/tools/capture-investor-demo.mjs`
- `contracts/alert-types.json`
- `contracts/datastreams.json`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/038_signed_channel_manifests.sql`
- `docs/BUILD_STATUS.md`
- `docs/DATA-PROVENANCE.md`
- `docs/DESIGN_AUDIT.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/investor-demo/README.md`
- `docs/investor-demo/screenshots/01-monitoring.jpg`
- `docs/investor-demo/screenshots/02-no-supply.jpg`
- `docs/investor-demo/screenshots/03-low-voltage.jpg`
- `docs/investor-demo/screenshots/04-high-voltage.jpg`
- `docs/investor-demo/screenshots/05-room-monitoring.jpg`
- `docs/investor-demo/screenshots/06-tenant-purchase.jpg`
- `docs/investor-demo/screenshots/07-joint-purchase-concept.jpg`
- `docs/investor-demo/screenshots/08-power-control.jpg`
- `docs/investor-demo/screenshots/09-monitoring-mobile.jpg`
- `docs/investor-demo/screenshots/captures.json`
- `docs/investor-demo/smartclamp-investor-demo-screenshots.zip`
- `docs/ui-overhaul/CHANGED-FILES.md`
- `docs/ui-overhaul/IMPLEMENTATION-NOTES.md`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `tools/export_runtime_contract.py`

## Access and sampled supply follow-up

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/db.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/supply_history.py`
- `apps/api/tests/test_supply_history.py`
- `apps/api/tests/test_viewers.py`
- `apps/web/app/devices/[id]/page.tsx`
- `apps/web/app/experience.css`
- `apps/web/app/history/page.tsx`
- `apps/web/app/settings/page.tsx`
- `apps/web/components/DeviceViewers.tsx`
- `apps/web/components/SupplyHistory.tsx`
- `apps/web/tests/supply-history.spec.ts`
- `apps/web/tests/viewer-access.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/DATA-PROVENANCE.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `tools/export_runtime_contract.py`

## Signed signal investigations follow-up

- `apps/api/app/__init__.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/live_workflows.py`
- `apps/api/app/trust.py`
- `apps/api/app/work.py`
- `apps/api/tests/test_trust.py`
- `apps/web/app/dashboard/utility/page.tsx`
- `apps/web/app/devices/[id]/page.tsx`
- `apps/web/app/support/tickets/[id]/page.tsx`
- `apps/web/components/DeviceTrust.tsx`
- `apps/web/tests/trust-review.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/039_signal_investigations.sql`
- `docs/BUILD_STATUS.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `tools/browser_qa.py`
- `tools/export_runtime_contract.py`

## Automation foundation and operations follow-up

- `firmware/include/automation_policy.hpp`
- `firmware/tests/automation_test.cpp`
- `firmware/README.md`
- `tools/verify.sh`
- `apps/api/app/live_devices.py`
- `apps/api/app/live_workflows.py`
- `apps/api/app/ops_metrics.py`
- `apps/api/tests/test_ops_metrics.py`
- `apps/web/app/ops/page.tsx`
- `apps/web/components/OperationsMetrics.tsx`
- `apps/web/tests/ops-metrics.spec.ts`
- `contracts/device-protocol.md`
- `database/migrations/040_transport_reports.sql`
- `docs/BUILD_STATUS.md`
- `docs/DATA-PROVENANCE.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `tools/browser_qa.py`

## Real SMTP email-contact acceptance

- `apps/api/tests/test_email_enrollment.py`
- `apps/web/tests/email-enrollment.spec.ts`
- `docs/ACCOUNT-ONBOARDING.md`
- `docs/BUILD_STATUS.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `tools/email_otp_qa.py`

## Report sharing and export follow-up

- `apps/api/app/reports.py`
- `apps/api/tests/test_api.py`
- `apps/web/app/experience.css`
- `apps/web/app/reports/page.tsx`
- `apps/web/components/MeasurementReport.tsx`
- `apps/web/components/ReportSharingQr.tsx`
- `apps/web/package-lock.json`
- `apps/web/package.json`
- `apps/web/tests/operations-journey.spec.ts`
- `docs/BUILD_STATUS.md`
- `docs/DATA-PROVENANCE.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/NEXT-CHAT-PROMPT.md`

## Consolidated scope, automation and resident authority checkpoint

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/automation.py`
- `apps/api/app/db.py`
- `apps/api/app/live_auth.py`
- `apps/api/app/live_devices.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/work.py`
- `apps/api/tests/test_api.py`
- `apps/api/tests/test_automation.py`
- `apps/api/tests/test_resident_authority.py`
- `apps/api/tests/test_sequence_security.py`
- `apps/api/tests/test_viewers.py`
- `apps/web/app/control/page.tsx`
- `apps/web/app/devices/[id]/automation/page.tsx`
- `apps/web/app/devices/[id]/page.tsx`
- `apps/web/app/reports/page.tsx`
- `apps/web/components/AppShell.tsx`
- `apps/web/components/AuthPage.tsx`
- `apps/web/components/AutomationSettings.tsx`
- `apps/web/components/OverviewDashboard.tsx`
- `apps/web/components/PowerControlPanel.tsx`
- `apps/web/tests/automation.spec.ts`
- `apps/web/tests/instrument-system.spec.ts`
- `apps/web/tests/operations-journey.spec.ts`
- `contracts/device-protocol.md`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/041_automation_policy_sync.sql`
- `database/migrations/042_revoke_browser_sequence_access.sql`
- `docs/BUILD_STATUS-HISTORY-2026-11-27.md`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/DATA-PROVENANCE.md`
- `docs/DESIGN_AUDIT.md`
- `docs/ELECTRICITY-FEATURE-CHECKLIST.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/ROUTE-INVENTORY.md`
- `docs/implementation/complete-register.json`
- `docs/sources/SmartClamp-Supplement-Complete-Coverage.md`
- `docs/sources/manifest.json`
- `firmware/include/automation_policy.hpp`
- `firmware/include/cloud_agent.hpp`
- `firmware/src/main.cpp`
- `firmware/tests/automation_test.cpp`
- `tools/export_runtime_contract.py`
- `tools/render_build_register.py`

## 27 November 2026 — scoped business settings

Typed immutable settings, fees frozen with provenance, advisory defaults separate from physical protection, scoped report expiry, public approved monthly prices and read-only staff access.

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/automation.py`
- `apps/api/app/device_experience.py`
- `apps/api/app/live_auth.py`
- `apps/api/app/live_devices.py`
- `apps/api/app/live_payments.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/reports.py`
- `apps/web/app/pricing/page.tsx`
- `apps/web/app/reports/page.tsx`
- `apps/web/components/AppShell.tsx`
- `apps/web/tests/operations-journey.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/ROUTE-INVENTORY.md`
- `docs/implementation/complete-register.json`
- `tools/export_runtime_contract.py`
- `apps/api/app/business_rules.py`
- `apps/api/tests/test_business_rules.py`
- `apps/web/app/ops/settings/`
- `apps/web/components/ConfiguredPlanPrice.tsx`
- `database/migrations/043_versioned_business_rules.sql`

## 27 November 2026 — own consent history and viewer withdrawal

- `apps/api/app/live_auth.py`
- `apps/api/app/onesignal_push.py`
- `apps/api/app/web_push.py`
- `apps/web/app/settings/page.tsx`
- `apps/web/tests/operations-journey.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/implementation/complete-register.json`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `apps/api/tests/test_consent_history.py`
- `apps/web/components/ConsentHistory.tsx`

## 27 November 2026 — regression and launch-input checkpoint

- `apps/web/tests/operations-journey.spec.ts`
- `docs/BUILD_STATUS.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `tools/render_build_register.py`
- `docs/verification/`

No additional product screen was redesigned in this verification batch.

## 27 November 2026 — measured building reconciliation

- `apps/api/app/__init__.py`
- `apps/api/app/business_rules.py`
- `apps/web/app/dashboard/landlord/buildings/[id]/rooms/page.tsx`
- `apps/web/tests/live-journey.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/DATA-PROVENANCE.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/implementation/complete-register.json`
- `apps/api/app/energy_reconciliation.py`
- `apps/api/tests/test_energy_reconciliation.py`
- `apps/web/components/EnergyReconciliation.tsx`

## 27 November 2026 — recorded building topology

- `apps/api/app/energy_reconciliation.py`
- `apps/api/tests/test_energy_reconciliation.py`
- `apps/web/app/dashboard/landlord/buildings/[id]/rooms/page.tsx`
- `apps/web/components/EnergyReconciliation.tsx`
- `apps/web/tests/live-journey.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/DATA-PROVENANCE.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/implementation/complete-register.json`
- `tools/browser_qa.py`
- `tools/render_build_register.py`
- `apps/web/components/BuildingTopology.tsx`

## 27 November 2026 — immutable closed-window evidence and consecutive review

- `apps/api/app/__init__.py`
- `apps/api/app/business_rules.py`
- `apps/api/app/energy_reconciliation.py`
- `apps/api/tests/test_energy_reconciliation.py`
- `apps/web/components/EnergyReconciliation.tsx`
- `apps/web/tests/live-journey.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/DATA-PROVENANCE.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `tools/browser_qa.py`
- `tools/render_build_register.py`
- `apps/api/app/energy_history.py`
- `apps/api/tests/test_energy_history.py`
- `apps/web/components/EnergyComparisonHistory.tsx`
- `database/migrations/044_energy_comparison_history.sql`
- `docs/verification/2026-11-27-energy-history.md`

## 27 November 2026 — responsive forms and Auth readiness profile

- `apps/web/app/experience.css`
- `apps/web/tests/redesign.spec.ts`
- `docs/BUILD_STATUS.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `tools/check_config.py`
- `tools/render_build_register.py`
- `apps/web/tests/responsive-coverage.spec.ts`
- `docs/ui-overhaul/RESPONSIVE-AUDIT-2026-11-27.md`
- `docs/verification/2026-11-27-responsive-auth.md`
- `tools/tests/test_check_config.py`

Shared styling affects form bounds/wrapping across pages. Individual page designs and backend state/control behaviour were intentionally untouched. Coverage and remaining states are documented in RESPONSIVE-AUDIT-2026-11-27.md.

## 27 November 2026 — opt-in automatic comparison recording

- `.env.example`
- `apps/api/.env.example`
- `apps/api/app/__init__.py`
- `apps/api/app/energy_history.py`
- `apps/web/components/EnergyComparisonHistory.tsx`
- `apps/web/tests/live-journey.spec.ts`
- `apps/web/tests/redesign.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/DATA-PROVENANCE.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `services/worker/worker.py`
- `tools/browser_qa.py`
- `tools/render_build_register.py`
- `apps/api/app/energy_schedule.py`
- `apps/api/tests/test_energy_schedule.py`
- `apps/web/components/AutomaticComparisonSchedule.tsx`
- `database/migrations/045_energy_comparison_schedules.sql`

## 27 November 2026 — scoped energy investigations and support handoff

- `apps/api/app/__init__.py`
- `apps/api/app/energy_history.py`
- `apps/api/app/live_resources.py`
- `apps/api/tests/test_energy_schedule.py`
- `apps/web/app/alerts/page.tsx`
- `apps/web/app/dashboard/utility/page.tsx`
- `apps/web/app/experience.css`
- `apps/web/app/support/tickets/[id]/page.tsx`
- `apps/web/components/AutomaticComparisonSchedule.tsx`
- `apps/web/components/EnergyReconciliation.tsx`
- `apps/web/tests/redesign.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/BUILD_STATUS.md`
- `docs/CONFIGURATION-INVENTORY.md`
- `docs/DATA-PROVENANCE.md`
- `docs/IMPLEMENTATION-WORK-PACKAGES.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/deployment/SUPABASE-FOLLOWUP-2026-11-27.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql`
- `docs/implementation/complete-register.json`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`
- `tools/browser_qa.py`
- `tools/render_build_register.py`
- `apps/api/app/energy_review.py`
- `apps/api/tests/test_energy_review.py`
- `apps/web/components/EnergyReviewQueue.tsx`
- `apps/web/tests/energy-review.spec.ts`
- `database/migrations/046_energy_review_cases.sql`
- `docs/verification/2026-11-27-energy-investigations.md`

## 2 December 2026 — account sessions

- `apps/api/app/account_sessions.py`
- `apps/api/app/__init__.py`
- `apps/api/app/providers.py`
- `apps/api/tests/test_account_sessions.py`
- `apps/web/components/AccountSessions.tsx`
- `apps/web/app/settings/page.tsx`
- `apps/web/tests/account-sessions.spec.ts`
- `tools/browser_qa.py`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `docs/implementation/complete-register.json`
- `docs/BUILD_STATUS.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/ui-overhaul/SCREEN-COVERAGE.md`

## 2 December 2026 — measurement history

- `apps/web/app/history/page.tsx`: date filtering, stable older/newer pagination, loaded-page qualification; approved shell, typography, charts and tables retained.
- `apps/api/app/measurement_history.py`, `apps/api/app/live_resources.py`: scoped pages and traversal cutoff.
- `apps/api/tests/test_measurement_history.py`, `apps/web/tests/measurement-history.spec.ts`: signed observations, cursor/scope checks and responsive UI journey.
- `tools/browser_qa.py`, `tools/export_runtime_contract.py`, `contracts/runtime-openapi.yaml`: opt-in 105-reading QA fixture and documented query parameters.
- Current register, remaining checklist, provenance and verification/handoff documents updated.

Other screens were not restyled: this batch extends the History feature and preserves the approved UI.

## 2 December 2026 — invited tenant setup

Changed `apps/api/app/live_auth.py`, `apps/web/components/AuthPage.tsx`, `apps/web/app/account/complete-profile/page.tsx`, `apps/web/lib/signin.ts`, `apps/web/app/join/page.tsx`, API/browser invitation tests, the existing landlord journey URL expectation, runtime contract/generator and current register/handoff/verification documents. Existing layouts, branding and navigation are retained; other screens were not restyled because this batch repairs invited-account setup.

## 2 December 2026 — footer accessibility

`apps/web/components/PublicShell.tsx` and the matching two selectors in `apps/web/app/globals.css` correct the footer heading hierarchy without changing styling. Production rebuild and actual Lighthouse runs on home/login/signup/guest Join passed 100/100 for accessibility. Sanitized dated verification files and register/handoff notes updated. Other UI is retained.

## 3 December 2026 — monthly report journey

Changed/new: `apps/api/app/report_schedule.py`, API registration, report aggregate CSV, legacy report preferences, `services/worker/worker.py`, migration 048; `apps/web/components/ReportSchedule.tsx`, `apps/web/components/MeasurementReport.tsx`, `apps/web/app/reports/page.tsx`; dedicated API/browser/config tests; optional `--reports` QA fixture; runtime contracts/generator; readiness checker and environment examples. Current register, migration bundle, provenance/configuration/verification/handoff documents updated.

The Reports page adds discoverable opt-in, actual completion and direct summary access. Other screens retain the approved UI; this batch does not restyle unrelated roles or navigation.

## 3 December 2026 — contextual alert actions

Changed `apps/web/lib/experience-actions.ts`, `apps/web/lib/experience-events.ts`, `apps/web/components/ExperienceProvider.tsx`, `apps/web/app/alerts/page.tsx`, `apps/web/app/billing/page.tsx` and link styling in `apps/web/app/experience.css`. Added `apps/web/tests/alert-actions.spec.ts` and optional `--actions` QA fixtures in `tools/browser_qa.py`. Dated verification and handoff documents updated. Other screens retain the approved design; existing alerts now lead to exact relevant destinations without changing financial/control authority.
