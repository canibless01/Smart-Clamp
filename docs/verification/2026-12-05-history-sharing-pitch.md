# SmartClamp history, sharing and pitch checkpoint - 5 December 2026

Implemented in this batch:

- Measured current/prior equal-period usage, exact integer totals and coverage. Missing periods are unknown; no whole-period savings claim under incomplete coverage.
- Electrical alert links to bounded observation-time history windows, with current device-context selection and independent API scope checks.
- Routine notifications use Mark read; warning/danger alerts keep acknowledge/remind actions.
- Shared-access request auditing and issuer-scoped, cursor-paged resident history, without recording request tokens, query values or phone numbers.
- Canonical firmware JSON interoperability for Unicode/control values, integer-only signing, payload bounds and rejecting noncanonical signed packets. Invalid signing results are not put into the journal.
- Quiet, visibility-aware workspace refresh with request cancellation and no timer-derived physical confirmation.
- Ten-page 16:9 actual-browser pitch screenshot PDF and full-HD PNG slides in a separate pitch folder.

Evidence and limits:

- Latest full isolated API run: 160 total, 159 passed, one dedicated SMTP skip. Targeted viewer tests passed after local migration057.
- All57 local migration hashes and the new valid lookup index were checked. No live Supabase mutation or new external migration receipt is claimed.
- All seven firmware targets compiled; native and actual C++/Python signed-message checks passed. No physical sensor/relay/modem acceptance was performed.
- Production web build passed. All21 responsive/checkbox checks passed across public and six workspace roles at390/768/1440 before the final quiet-refresh change; targeted refresh, history and sharing checks cover the subsequent change. This is not whole-site functional acceptance.
- The real local GoTrue/PostgreSQL/API sharing journey passed: grant, guest reading, access-history visibility and revoke. QA services were resumed after the environment restarted; the database was not reset.
- PDF verified at10 pages, 1920x1080 landscape; every page retains the isolated-QA disclosure. Selected rendered pages were visually inspected. Screenshots show the isolated walkthrough, not customer payments or qualified hardware feedback.

Source screens changed: `/history`, `/alerts`, `/devices/[id]`, and sharing disclosures within `/settings`. Landlord room monitoring now honours its existing refresh setting through the shared workspace loader. Other public/workspace page source files were preserved because this batch adds these specific journeys, not a redesign. Untouched pages in the responsive sweep were checked for geometry and checkbox alignment only. Production HAL, safe physical commissioning, account data-rights fulfilment, no-meter settlement and other open register items remain unfinished.

Migration057 only adds the resident/device audit lookup index. Use `docs/deployment/migrations-through-057.json` with the latest pushed source; do not reset the live database or rerun applied migrations.

Files changed since the previous history-zoom checkpoint, including the pitch artifacts:

- `.gitattributes`
- `apps/api/app/db.py`
- `apps/api/app/live_resources.py`
- `apps/api/app/supply_history.py`
- `apps/api/tests/test_usage_comparison.py`
- `apps/api/tests/test_viewer_audit.py`
- `apps/web/app/alerts/page.tsx`
- `apps/web/app/devices/[id]/page.tsx`
- `apps/web/app/history/page.tsx`
- `apps/web/components/ConsentHistory.tsx`
- `apps/web/components/DeviceViewers.tsx`
- `apps/web/components/RecordWorkspace.tsx`
- `apps/web/components/UsageComparison.tsx`
- `apps/web/components/ViewerAccessHistory.tsx`
- `apps/web/lib/experience-actions.ts`
- `apps/web/lib/history-window.ts`
- `apps/web/tests/chart-zoom.spec.ts`
- `apps/web/tests/history-comparison.spec.ts`
- `apps/web/tests/investor-demo.spec.ts`
- `apps/web/tests/responsive-coverage.spec.ts`
- `apps/web/tests/viewer-access-history.spec.ts`
- `apps/web/tests/viewer-access.spec.ts`
- `apps/web/tests/workspace-refresh.spec.ts`
- `contracts/runtime-openapi.yaml`
- `contracts/runtime-routes.json`
- `database/migrations/057_viewer_access_audit_index.sql`
- `docs/FULL-REMAINING-2026-12-04.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/deployment/SQL-CHAT-CATCHUP-2026-12-04.md`
- `docs/deployment/migrations-through-057.json`
- `docs/pitch/2026-12-05/README.md`
- `docs/pitch/2026-12-05/SmartClamp-Pitch-Screenshots.pdf`
- `docs/pitch/2026-12-05/SmartClamp-Presentation-Slides.zip`
- `docs/pitch/2026-12-05/captures.json`
- `docs/pitch/2026-12-05/screenshots/01-daily-controls.png`
- `docs/pitch/2026-12-05/screenshots/02-electrical-monitoring.png`
- `docs/pitch/2026-12-05/screenshots/03-supply-absent.png`
- `docs/pitch/2026-12-05/screenshots/04a-low-voltage.png`
- `docs/pitch/2026-12-05/screenshots/04b-high-voltage.png`
- `docs/pitch/2026-12-05/screenshots/05-individual-purchase.png`
- `docs/pitch/2026-12-05/screenshots/06-joint-allocation.png`
- `docs/pitch/2026-12-05/screenshots/07-landlord-rooms.png`
- `docs/pitch/2026-12-05/screenshots/08a-control-pending.png`
- `docs/pitch/2026-12-05/screenshots/08b-control-feedback.png`
- `docs/pitch/2026-12-05/screenshots/09a-mobile-actions.png`
- `docs/pitch/2026-12-05/screenshots/09b-mobile-instruments.png`
- `docs/pitch/2026-12-05/screenshots/brand.png`
- `docs/pitch/2026-12-05/slides/01.png`
- `docs/pitch/2026-12-05/slides/02.png`
- `docs/pitch/2026-12-05/slides/03.png`
- `docs/pitch/2026-12-05/slides/04.png`
- `docs/pitch/2026-12-05/slides/05.png`
- `docs/pitch/2026-12-05/slides/06.png`
- `docs/pitch/2026-12-05/slides/07.png`
- `docs/pitch/2026-12-05/slides/08.png`
- `docs/pitch/2026-12-05/slides/09.png`
- `docs/pitch/2026-12-05/slides/10.png`
- `docs/verification/2026-12-05-history-sharing-pitch.md`
- `firmware/README.md`
- `firmware/include/cloud_agent.hpp`
- `firmware/include/wire.hpp`
- `firmware/src/prototype_nodemcu.cpp`
- `firmware/tests/wire_test.cpp`
- `tools/build_pitch_pdf.py`
- `tools/capture_pitch_screenshots.mjs`
- `tools/export_runtime_contract.py`
- `tools/test_firmware_wire.py`
