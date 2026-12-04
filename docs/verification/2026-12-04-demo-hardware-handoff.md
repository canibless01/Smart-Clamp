# Demo correction and complete hardware/SQL handoff — 4 December 2026

Fixed a real CSS defect: unit-label styling also matched every nested rolling-number span, shrinking the demo digits to 10px. Unit-only direct-child selectors preserve full-size instrument readouts. Compacted the overview room-control/credit tiles so the gauges are not buried below large empty rectangles. Added a fuel bar based on explicitly fictional funding reference; no physical meter balance is implied. The approved typography, forest/sage palette, normal navigation, pending-feedback behavior, monitoring-only capability behavior and isolated-QA disclaimers remain.

Regenerated nine actual desktop/mobile browser screenshots, gallery and separate ZIP using a reproducible capture script. They do not demonstrate live hardware. The owner’s b0gtke2aa Vercel URL redirected this environment to Vercel sign-in; deployed content there was not verified. GitHub supplies exact preview deployment URLs; no alias is invented and no manual publication was performed.

## Evidence

- Production Next build passed.
- Seven investor/instrument browser tests passed, including computed readout-versus-unit font sizing at 390/768/1440, no overflow, protected simulated control, independent purchase, monitoring-only behavior and no production API calls.
- Native policy/runtime/link/latching/prepaid/automation/crypto tests and contract/OpenAPI checks passed. C++ firmware JSON/HMAC/RSA interoperability with independent Python fixtures passed. These are host/software checks, not physical ESP qualification.
- All 56 migration hashes matched the generated expected-checkout manifest. No migration was added or applied externally.
- Full inventory enumerates all 224 unique IDs, including 63 Built launch paths with their remaining acceptance, 125 non-Built launch requirements and 36 deferred requirements. Prototype and production-reference BOMs are distinguished; the 32-row cost CSV has blank supplier/pricing fields rather than invented costs.

## Hardware boundary

Owner selected the existing ESP8266 prototype first and is sending exact connections. This repository currently has ESP32 builds; its entry point does not instantiate production sensor/actuator/GSM/local-link adapters. The working older Blynk sketch is not present in the available repository/history. No GPIO/ADC pin was guessed or energized. Board-specific driver port and physical acceptance remain dependent on the actual tested connections/calibration. The logical site contract is shared; one binary/pinout is not universal.

## Screen coverage / changed files

Only `/demo` and shared gauge-number CSS change. Other routes retain their existing approved UI; no backend behavior changes. Older screenshot assets are refreshed only within the separate investor-demo folder.

- `apps/web/app/experience.css`
- `apps/web/app/globals.css`
- `apps/web/components/InvestorDemo.tsx`
- `apps/web/tests/investor-demo.spec.ts`
- `docs/ESP-CONNECTION-STATUS-2026-12-04.md`
- `docs/FIRMWARE-UPDATES.md`
- `docs/FIRST-SMARTCLAMP-WALKTHROUGH.md`
- `docs/FULL-REMAINING-2026-12-04.md`
- `docs/LAUNCH-INPUTS.md`
- `docs/NEXT-CHAT-PROMPT.md`
- `docs/REMAINING-IMPLEMENTATION.md`
- `docs/deployment/SQL-CHAT-CATCHUP-2026-12-04.md`
- `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`
- `docs/deployment/migrations-through-056.json`
- `docs/hardware/COSTING-BOM-2026-12-04.md`
- `docs/hardware/costing-bom-2026-12-04.csv`
- `docs/investor-demo/README.md`
- `docs/investor-demo/gallery.html`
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
- `tools/capture_investor_demo.mjs`
- `docs/verification/2026-12-04-demo-hardware-handoff.md`
