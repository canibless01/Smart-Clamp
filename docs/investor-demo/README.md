# SmartClamp instrument investor demo — refreshed 4 December 2026

This is a separate investor-demo folder. None of its screenshots were added to the earlier 86-image QA gallery. The images are actual browser captures of the new interactive `/demo` route, with the simulated-data banner visible.

## Open and try it

The Next.js frontend serves `/demo`. It needs no Supabase database, API, account, SMS provider or payment keys. Select a workspace, choose a demo tenant identity and supply scenario, then use the navigation. State stays in this browser tab's memory and resets on reload or Reset walkthrough. No production authentication tokens are created and no production API calls are made.

The current source route is `/demo`. The owner-provided Vercel deployment `https://smartclamp-b0gtke2aa-canibless01-5367s-projects.vercel.app/demo` redirects this environment to Vercel sign-in, so its exact deployed content/version was not verified. A Git push or new local screenshot does not replace an immutable older deployment URL. Open the latest authorized preview built from the current `ui-revamp` commit; no manual publication occurred here. Do not claim an unverified public preview address.

The refreshed UI retains the approved forest/sage design, arc gauges and trends, fixes a CSS rule that shrank rolling digits to 10px, compacts the top action/credit tiles and adds a sample credit fuel bar. The capture script is `tools/capture_investor_demo.mjs`; screenshots are actual browser captures and reduced motion is used for reproducibility. The isolated-QA banner and physical/financial disclaimers remain visible.

## Correct shared-meter model

Each tenant buys units credited to their own room's SmartClamp, even when the building has one shared central meter. One room's usage does not consume another room's allocation. It is not primarily a landlord-controlled splitting system.

The demo also illustrates an optional **new joint purchase** with explicit allocations across rooms. Allocations must sum exactly to the funded demo purchase, using integer Wh. This is not a transfer of another tenant's existing credit. The real application now has guarded new-vend gift allocation and consented held-credit review, off by default pending acceptance. This demonstration does not call or validate those production paths.

Landlord mode shows room power and usage, not tenant credit balances or supply controls. The tenant-identity selector switches between fictional demo personas; it is not a permission model for access to real tenants.

## Why the request code existed

Production remote control currently requires an operation-bound, short-lived SMS step-up confirmation. A saved browser login may remain open on an unattended/shared device, and a physical switching action has more consequence than viewing measurements. The code proves a second confirmation and prevents reuse for a different device/action. It is not a meter number or unit-sharing code.

This investor demo creates a pending simulated request without SMS; only the explicit Inject feedback action changes its sample state. That action is labelled isolated QA and is not a signed hardware receipt. Production SMS requirements have **not** been silently removed. A future recent-authentication/trusted-session alternative should preserve device/action scope, expiry, ownership, replay resistance, independent restrictions and physical feedback before replacing that policy.

## Scenarios to demonstrate

1. Tenant → Overview: supply available, 230 V, measured current and real power, room credit, usage chart.
2. Supply scenario → No electricity supply: voltage/power fall to zero, while grid status and relay position remain separate.
3. Low or high voltage: visible warning and simulated protection. Returning voltage to normal does not automatically turn the relay back on.
4. Offline: readings and supply are unknown, rather than falsely reporting an outage; simulated commands are rejected.
5. Landlord → Rooms & usage: three rooms, separate current power and daily energy, without tenant spending/control privileges.
6. Tenant → Buy electricity: a normal purchase changes only the selected tenant's balance. Try optional joint-purchase allocation, including a deliberately incorrect total.
7. Power control: direct simulated switching, with protection/zero-credit restrictions preserved. Turning a relay on during an outage does not restore the grid.

Demo voltage warning limits 180–250 V and example tariff ₦100/kWh are explicitly illustrative, not approved production safety settings or actual commercial pricing. The demo does not identify individual appliances from aggregate clamp data.

## Real application improvements included

- Homeowner/resident dashboards now expose signed-reading voltage(V) and current(A), alongside real power(W). Missing/stale observations remain distinguishable from current measurements.
- Optional `VOLTAGE_WARNING_LOW_MV`/`VOLTAGE_WARNING_HIGH_MV` configure **display-only** voltage advisories. No default hardware thresholds are installed. Limits must be reviewed for the installation; this display does not issue commands or confirm physical protection.
- Landlord room records now expose scoped per-room supply, electrical measurements and recorded measured daily consumption in Lagos time. Unavailable intervals are not reported as zero consumption; private tenant wallets are excluded.
- Production control confirmation, actual payment/ledger processing, Auth guards and physical qualification requirements remain intact.

Low current alone is not evidence of bad voltage: a room may simply have little load. Low/high voltage warnings must be based on voltage observations and reviewed limits.

## Screenshots

[Open the separate visual index](gallery.html) · [Download screenshot pack](smartclamp-investor-demo-screenshots.zip)

- [Supply present, voltage, current, real power and independent room credit](screenshots/01-monitoring.jpg)
- [Electricity absent: grid supply and relay position are different](screenshots/02-no-supply.jpg)
- [Low-voltage warning with simulated protection](screenshots/03-low-voltage.jpg)
- [High-voltage warning with simulated protection](screenshots/04-high-voltage.jpg)
- [Landlord monitoring of three rooms; no tenant wallet spending or switching authority](screenshots/05-room-monitoring.jpg)
- [An individual tenant purchase credits only that tenant’s SmartClamp](screenshots/06-tenant-purchase.jpg)
- [Optional joint-purchase allocation concept; production flow not implemented](screenshots/07-joint-purchase-concept.jpg)
- [Direct simulated power control with no SMS and no real hardware](screenshots/08-power-control.jpg)
- [Phone-sized investor walkthrough](screenshots/09-monitoring-mobile.jpg)

## Validation

The production web build and 61 real local API integration tests pass. Four production-browser demo tests pass: independent room purchases and balanced joint allocation; offline/protection/manual-restore behavior without production API calls or tokens; WCAG AA checks and phone-width layout. All 37 production-browser checks pass, including the updating-trace and uncertain-reading UI checks. Screenshots are captured from the running demo, not generated images. No production SQL or hardware commands were sent.

The UI uses natural product wording with one persistent Interactive demo banner. Sample-data, prototype allocation, tariff and safety boundaries remain documented here; the screen no longer repeats simulated/demo labels on every metric or action.

## Verified hosted preview

GitHub reports a successful Vercel deployment for 5225bc5 at https://smartclamp-b0gtke2aa-canibless01-5367s-projects.vercel.app/demo . A guest request redirects to Vercel login, so this is an owner/team preview, not a freely accessible investor link. Configure Vercel Deployment Protection or obtain an authorised share link before inviting outside investors. Subsequent Git pushes may create new preview URLs through the existing integration; no protection settings were changed by this work.

## Visual instrument update

The latest captures use shared arc gauges, separate voltage/current/power trend traces, an electricity-flow diagram and a standard power-symbol switch. The fictional stream updates every two seconds; reduced-motion preferences pause it. Phone controls remain readable and setup selectors collapse under View & scenarios. The real monitoring/history/control pages reuse these instruments without inventing readings or bypassing confirmation. See `../VISUAL-INSTRUMENTS.md` for data/scale/missing-value boundaries.

The Rooms view now includes Power now / Recorded today comparison bars, reused by the actual landlord room page. Exact room records remain expandable. The bars do not grant wallet or control privileges and do not turn missing readings into zero. The frontend follow-up passed its build and six targeted browser checks after the full instrument regression.

## A-to-Z instrument follow-up — 26 November 2026

The nine captures are refreshed from the actual isolated walkthrough. Its cockpit now uses one compact relay rocker, a separate green power dial, blue sliding voltage meter, violet current ladder and copper credit tank. The phone view uses a compact header and fixed bottom navigation. Opening the trends drawer retains the three exact measured-example traces. Relay requests remain pending until the explicit QA feedback action; screenshot 08 shows that pending request. Reset clears earlier QA toasts, so a previous purchase confirmation does not obscure a fresh walkthrough.

This is visual and software QA evidence, not physical hardware proof. Signed production feedback, hardware qualifications, provider acceptance and all remaining catalogue gaps retain their existing boundaries. See ../BUILD_STATUS.md and ../DESIGN_AUDIT.md.

## Current visual baseline (supersedes the experimental follow-up above)

The owner requested restoration of the clean light screenshot and clarified that feature completion is the priority. The current captures restore that page composition and navigation, with only subtle voltage/current panel tints and small SVG identifiers. The dark cockpit and bold colour/shape experiment is discarded. Pending QA feedback, sample-data disclosures and opt-in audio remain functional additions. Backend/shared-live work does not turn the sample walkthrough into a real account or physical hardware test.
