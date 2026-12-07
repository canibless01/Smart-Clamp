# Complete SmartClamp remaining-work inventory — 4 December 2026

Every one of the 224 registered requirements appears once below. Status is from the current checked-out code, not a claim of live deployment. Launch: 188 (67 Built, 84 Partial, 1 Stub, 36 Missing); deferred: 36. A Partial item may have working software and still need code, hardware/provider integration or acceptance. A Built item still lists its exact outstanding acceptance. These are not completion percentages.

Additional cross-cutting launch work: apply/check current SQL through 057; supply API/Auth/database/proxy origins and secrets; run API, electricity and billing workers; configure Google/phone/SMTP, Paystack/vending and notification providers; approve tariffs/prices/policies; provision device keys and signing keys; qualify physical hardware, OTA recovery and topology; complete mobile/PWA/push/accessibility/live role journeys; supply approved company/legal/contact content. No live SQL, provider transaction, device qualification or publication is implied.

## A. Accounts and account lifecycle

- **A01 — Phone and email/password signup, login and verification** (Launch; Built). Remaining: Live project phone provider is disabled; configure and verify real handset/inbox delivery. Configuration: Current: Supabase Auth provider settings
- **A02 — Google PKCE signup/login and profile completion** (Launch; Built). Remaining: Google credentials and approved redirects need live acceptance. Configuration: Current: Supabase Google provider; APP_ORIGIN
- **A03 — Explicit versioned terms/privacy acceptance** (Launch; Built). Remaining: Replace provisional legal text/version with approved copy. Configuration: Current: LEGAL_TERMS_VERSION; LEGAL_PRIVACY_VERSION
- **A04 — Verified contact enrollment and account recovery** (Launch; Built). Remaining: Live SMTP/SMS acceptance; local real GoTrue/SMTP OTP checks pass. Configuration: Current: Supabase Auth SMTP/SMS/recovery settings
- **A05 — Persistent refresh, logout and private-route guards** (Launch; Built). Remaining: Deployed API/session acceptance and browser/device coverage. Configuration: Current: Supabase JWT/refresh settings
- **A06 — Role cards, invite-forced tenant role, enabled role discovery** (Launch; Built). Remaining: Valid room invitations constrain new account/profile setup to tenant, retain explicit legal consent and return to explicit room acceptance. Existing trusted roles remain unchanged. Live Google provider and deployed role journeys still require acceptance. Configuration: Current: enabled public roles; expiring/revocable room invitations; pending browser invitation
- **A07 — Session/device list and sign out other sessions** (Launch; Built). Remaining: Own session metadata and provider-backed sign-out-other-refresh-sessions are implemented. Deployment backend needs read access to Auth session metadata; existing access JWTs may remain usable until expiry. Confirm intended live GoTrue compatibility. Configuration: Current: managed Auth sessions; no browser Auth-table grants or invented device identity
- **A08 — Rate limits, lockout and security messaging** (Launch; Built). Remaining: Shared configurable database-backed temporary attempt caps, clear retry messaging and provider-429 preservation are locally verified. Confirm deployed ingress client attribution, approved capacity and Supabase provider limits; no permanent account lockout is fabricated. Configuration: Current: AUTH_RATE_LIMIT_SECRET; AUTH_RATE_<GROUP>_NETWORK/CONTACT; TRUSTED_PROXY_HOPS
- **A09 — Action-bound step-up verification** (Launch; Built). Remaining: Live SMS provider acceptance; retain distinct hashes per sensitive action. Configuration: Current: Supabase phone verification
- **A10 — Populated real review accounts for all roles** (Launch; Missing). Remaining: Build guarded staging account/data provisioning, secure credential output and role journey matrix; no live fake metrology or real charges. Configuration: Proposed: review environment; isolated project guards

## B. Configuration, entitlements and rollout

- **B01 — Server feature flags and capability checks** (Launch; Partial). Remaining: Complete per-building/per-organisation overrides and uniform enforcement on every gated handler. Configuration: Current: feature_flags; proposed: scoped flag overrides
- **B02 — Versioned audited configuration editor** (Launch; Built). Remaining: Typed setting registry and administrator editor; immutable scope versions, CAS, effective dates, restore-as-new-version and old/new audit. Provider approval remains external. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B03 — Subscription prices and frequencies** (Launch; Partial). Remaining: Provider-verified quotes, hosted checkout, recurring consent, exactly-once verified charges, paid/grace expiry and hosted stop-renewal management implemented. Live merchant acceptance, refunds/chargebacks, mid-period plan changes and financial operator resolution remain. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B04 — Discounts, grace and retention rules** (Launch; Partial). Remaining: Approved cadence discounts and grace are applied to immutable contracts; paid/grace expiry is enforced during authentication and worker reconciliation. Live acceptance and retention/renewal-reminder workflow remain. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B05 — Configurable payment markup/fees and tariff provenance** (Launch; Built). Remaining: Scoped audited fee/markup rules resolve into immutable quotes with rule-version provenance. Approved actual values and provider acceptance remain external. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B06 — Installation protection profiles and approved ranges** (Launch; Partial). Remaining: Separate install-approved limits from display bands; eliminate fixed production protection values. Configuration: Proposed: installation.protection_profiles; hardware hard limits
- **B07 — Drift windows and privacy thresholds** (Launch; Partial). Remaining: Scoped gap/skew/tolerance/consecutive-window rules and durable window counting are implemented. Calibration approval and aggregate privacy cohort policies remain open. Configuration: Proposed: reconciliation.*; privacy.minimum_cohort
- **B08 — Alert repeat, quiet hours and report lifetime rules** (Launch; Partial). Remaining: Report link lifetime is scoped/versioned; alert repeat/escalation intervals still need configuration. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B09 — Role and payout programme switches** (Deferred; Partial). Remaining: Deferred agent/referrer signup remains unavailable through typed registry; programme/training/payout implementation remains deferred. Configuration: Current: typed business_rule_versions registry, scoped environment fallback; see CONFIGURATION-INVENTORY.md
- **B10 — Per-environment defaults with validation** (Launch; Partial). Remaining: Document existing vs proposed keys; missing paid prices remain unset; enforce security/rating bounds. Configuration: Environment defaults plus approved persisted rules

## C. Device identity, topology and capabilities

- **C01 — Unique factory credentials and hashed customer claims** (Launch; Built). Remaining: Secure operational issuance and physical identity acceptance. Configuration: Current: DEVICE_HMAC_ENCRYPTION_KEY
- **C02 — One-time installer key delivery/bootstrap** (Launch; Partial). Remaining: Secure BLE/bootstrap identity and one-time browser delivery with durable installation acknowledgement. Configuration: Proposed: bootstrap lease and provisioning transport
- **C03 — Device profile and fitted channel manifest** (Launch; Partial). Remaining: Complete hardware role/relay/voltage/uplink declaration and qualified production adapters. Configuration: Current: signed channel manifests; proposed: install capabilities
- **C04 — Room/building/pole/transformer topology registry** (Launch; Partial). Remaining: Landlord-scoped versioned building comparison topology editor is built: immutable interval history, CAS/idempotency, cross-building rejection and audit. Full pole/transformer/meter-source migration, provisioning association and physical wiring qualification remain open. Configuration: Current: buildings.topology_version and validity-bounded topology_edges
- **C05 — Signed device ingest, deduplication and replay checks** (Launch; Built). Remaining: Physical secure key storage and recovery qualification. Configuration: Current: key/config epochs and device credentials
- **C06 — Signed polling, trusted-time binding and epochs** (Launch; Built). Remaining: Physical clock drift, power-loss and key-rotation acceptance. Configuration: Current: device epochs; deployment HTTPS/CA
- **C07 — Hardware-agnostic adapters and configuration** (Launch; Partial). Remaining: Approved BOM/pins and actual metrology/actuator/GSM/link adapter instantiation. Configuration: Proposed: qualified per-board manifest
- **C08 — Months of durable offline readings and catch-up** (Launch; Partial). Remaining: Qualified storage sizing/wear, outage hold-up and long-duration/backfill testing. Configuration: Proposed: journal retention/report cadence
- **C09 — Device lifecycle and firmware provenance** (Launch; Partial). Remaining: Manufacture batch, install/safety identities and complete lifecycle query/UI. Configuration: Proposed: lifecycle records

## D. Daily dashboard and measured history

- **D01 — Approved light dashboard and familiar navigation** (Launch; Built). Remaining: Keep current appearance; no repeated visual redesign. Configuration: No business value introduced by this item.
- **D02 — Room power and credit priority; monitoring-only variant** (Launch; Built). Remaining: Physical relay/credit acceptance and current high-priority browser checks. Configuration: No business value introduced by this item.
- **D03 — Power/voltage/current gauges, traces and unknown states** (Launch; Built). Remaining: Hardware qualification and full installation scale coverage. Configuration: Current: signed channel declaration
- **D04 — Shared authenticated live stream** (Launch; Built). Remaining: Production streaming capacity; finish non-core role dataset live updates. Configuration: Current: bounded SSE; direct Supabase Realtime is not enabled
- **D05 — Historical charts, counter labels and exact readings** (Launch; Built). Remaining: Stable scoped pagination, Lagos date filtering, keyboard-accessible page zoom, exact readings, measured equal-period comparisons with explicit unknown coverage, and observed-time alert drill-down links are implemented. Deployed real-account/hardware acceptance remains; no missing interval is estimated. Configuration: Current: bounded history days 1/7/30 and page size 1–100
- **D06 — Sampled supply hours and unknown coverage** (Launch; Built). Remaining: Continuous qualified device supply-duration acceptance; do not equate kWh with uptime. Configuration: Current: SUPPLY_PRESENT_MIN_MV; proposed: bounded coverage gap
- **D07 — Source-backed peaks, daily/monthly energy and typical-hour comparison** (Launch; Partial). Remaining: Closed Lagos day/month aggregates and sampled peak added locally; typical-hour comparison, full aggregation acceptance and real Auth/schema concurrency remain. Configuration: Closed Lagos day/month windows; further aggregation policy unapproved
- **D08 — First-link onboarding/checklist and sensory sequence** (Launch; Partial). Remaining: Real account first-run state, checklist persistence and reported-data-only welcome progression. Configuration: No business value introduced by this item.
- **D09 — Unified meter-only, clamp-only and combined account view** (Launch; Partial). Remaining: Manual meter records now appear in history and overview alongside device data, without fabricating measurements. Optical-reader data, complete unified source-aware analytics and deployed acceptance remain. Configuration: No business value introduced by this item.
- **D10 — Capability-specific voltage/current absence states** (Launch; Partial). Remaining: Overview and history explain undeclared channels without inferring hardware. Audit the remaining sensor surfaces and qualify fitted hardware. Configuration: No business value introduced by this item.

## E. Relay control and actuation integrity

- **E01 — Operation-bound manual request and phone confirmation** (Launch; Built). Remaining: Deployed phone/provider and physical device acceptance. Configuration: No business value introduced by this item.
- **E02 — Signed receipt-only ON/OFF and explicit uncertain/expired states** (Launch; Built). Remaining: Extend equivalent physical receipts to local protection/schedule/budget transitions. Configuration: No business value introduced by this item.
- **E03 — Latching driver interlocks, feedback and durable intent** (Launch; Partial). Remaining: Instantiate qualified hardware adapters; electrical and reboot failure testing. Configuration: Proposed: qualified pulse/cooldown/hard limits
- **E04 — Independent protection/wallet/budget/schedule/manual restrictions** (Launch; Partial). Remaining: Integrate all policies and receipts into the actual application; no automatic clearing of unrelated reasons. Configuration: No business value introduced by this item.
- **E05 — Current resident owns write/financial authority** (Launch; Partial). Remaining: API scope tests and full browser regression passed; production account/device acceptance remains. Configuration: No business value introduced by this item.
- **E06 — Maintenance-only landlord bulk actions** (Launch; Missing). Remaining: Consent/notice, scoped step-up, per-room requests/receipts; no rent or punitive action. Configuration: Proposed: maintenance authority and notice rules
- **E07 — Last relay events with source and actor** (Launch; Partial). Remaining: Include local schedule/budget/protection receipts, not only manual cloud commands. Configuration: No business value introduced by this item.

## F. Offline schedules and budgets

- **F01 — Daily/monthly durable offline budget engine** (Launch; Partial). Remaining: Qualified store/counter/clock/actuator application integration and physical acceptance. Configuration: Proposed: per-device signed user budgets
- **F02 — Weekly offline allowed windows and manual-OFF rule** (Launch; Partial). Remaining: Structured window editing, configured templates and weekly preview are built. Per-trigger execution receipts and full qualified runtime integration remain. Configuration: Current WIP: explicit preserve-manual-OFF policy
- **F03 — Versioned action-confirmed cloud settings** (Launch; Partial). Remaining: Cloud/UI/configuration receipt path tested; qualified runtime execution and per-trigger feedback remain unfinished. Configuration: Current WIP: AUTOMATION_ENABLED; qualification flag
- **F04 — Signed poll offer and configuration receipts** (Launch; Partial). Remaining: Commissioning image truthfully rejects unqualified execution; qualified firmware must actually apply/journal policy. Configuration: No business value introduced by this item.
- **F05 — Extra daily allowance and midnight/month reset** (Launch; Partial). Remaining: Device-reported remaining units, reset events and physical receipts; wallet funding remains separate. Configuration: No business value introduced by this item.
- **F06 — 80/100 percent alerts and budget progress** (Launch; Missing). Remaining: Signed live policy state, threshold transitions and source-backed remaining allowance. Configuration: Proposed: budget warning fractions and notification rules
- **F07 — Schedule templates, preview and hours saved** (Launch; Partial). Remaining: Versioned scoped template catalogue, structured staff/customer window editors, daily/weekday repeat, overnight/week-boundary handling and visual Lagos-week preview are built. Measured hours saved remains unimplemented and requires attributed signed relay/supply evidence; planned hours are not savings. Configuration: Current: automation.schedule_templates; optional AUTOMATION_SCHEDULE_TEMPLATES_JSON
- **F08 — Handover disables old policy and reanchors new resident** (Launch; Partial). Remaining: Native/API handover and new-subject anchor tests pass; real hardware acceptance remains. Configuration: No business value introduced by this item.

## G. Protection, override and appliance guidance

- **G01 — Installation-specific voltage/current display advisories** (Launch; Built). Remaining: Production manifest/calibration acceptance; display bands do not configure protection. Configuration: No business value introduced by this item.
- **G02 — Installer-approved physical operating limits** (Launch; Partial). Remaining: Replace fixed reference thresholds with validated signed installation profiles. Configuration: Proposed: voltage/current/power bands, dwell, restore and rated hard limits
- **G03 — Alert-only/auto-cut/auto-restore protection modes** (Launch; Missing). Remaining: Persist, step-up, signed sync, offline enforcement and receipts; monitoring-only devices have alert settings only. Configuration: Proposed: protection mode/profile
- **G04 — Stable-window restore and reported countdown** (Launch; Partial). Remaining: Device-reported stable interval and qualified restoration receipt; do not timer-confirm switching. Configuration: Proposed: approved restore stability window
- **G05 — Low-voltage bounded override** (Launch; Missing). Remaining: Risk sheet, acknowledged appliance guidance, step-up, signed timebox and local expiry/hard-floor enforcement. Configuration: Proposed: approved override durations and hard floor
- **G06 — High-voltage strict bounded override** (Launch; Missing). Remaining: Stronger warning/hold-or-type confirmation, approved hardware envelope, expiry/recovery and receipts. Configuration: Proposed: approved override policy; never arbitrary unsafe limits
- **G07 — Current/power overload and spike policy** (Launch; Partial). Remaining: Qualified load thresholds/dwell and current/power trip receipts. Configuration: Proposed: install-specific current/power limits
- **G08 — Appliance inventory and sensitivity guidance** (Launch; Built). Remaining: Publish reviewed manufacturer/installer guidance and run live account acceptance. Private version-safe inventory, unknown-preserving nameplate/sensitivity, authorized associations and configured topic/category checklists are implemented. No measured appliance attribution or protection clearing. Configuration: Current: appliances.guidance_rules; optional APPLIANCE_GUIDANCE_JSON
- **G09 — Linked smart-plug turn-off action** (Deferred; Stub). Remaining: Partner adapter, consent, state receipts and actual accessory availability. Configuration: Proposed: plug provider flags

## H. Electricity wallet and payment lifecycle

- **H01 — Private unit/cash/reserved balances and immutable ledgers** (Launch; Built). Remaining: Real merchant/physical prepaid qualification; occupied-room owner privacy tightening is WIP. Configuration: No business value introduced by this item.
- **H02 — Itemized frozen quote, fees and destination** (Launch; Built). Remaining: Live tariff/catalogue/merchant configuration. Configuration: Current: tariffs; payment fee/markup environment settings
- **H03 — Paystack checkout, verified callback and reconciliation** (Launch; Built). Remaining: Actual merchant credentials, live transactions and callback deployment. Configuration: Current: PAYSTACK_*
- **H04 — VTPass vending/requery and actual delivered units** (Launch; Built). Remaining: Real merchant/device acceptance; no claim meter loaded merely from account payment. Configuration: Current: VTPASS_*
- **H05 — STS delivery, key-change tokens and entry acknowledgement** (Launch; Partial). Remaining: Actual meter compatibility/entry evidence and external STS certification; no certification claim. Configuration: No business value introduced by this item.
- **H06 — Duplicate/failed/pending/reversed payment outcomes** (Launch; Partial). Remaining: Complete provider reversal/refund lifecycle and visible reconciliation cases. Configuration: Proposed: provider-specific reconciliation policies
- **H07 — Automatic recharge with consent and caps** (Launch; Missing). Remaining: Verified reusable mandate, durable charge identity, limits, pause/cancel, uncertain reconciliation and user UI. Configuration: Proposed: recharge mandate, threshold, per-day/month caps
- **H08 — Subscription collection separate from electricity** (Launch; Partial). Remaining: Separate recurring platform checkout/charge ledger, signed-event processing, provider renewal status and hosted cancellation management implemented; never writes electricity credit or relay state. Bounded restart-safe lost-event recovery and private paged payment history are implemented. Refunds/chargebacks, operator resolution and live merchant acceptance remain. Configuration: Proposed: approved prices/cadence/discount/grace
- **H09 — Payment receipts and billing export** (Launch; Partial). Remaining: Complete own-account electricity/platform/shared CSV exports and private stable receipt/review pagination are implemented. CSV preserves exact integer units/value, blanks unknown facts and neutralizes spreadsheet formula text. Native PDF/XLSX artifacts, optional receipt delivery and provider-specific refunds remain; CSV is not a tax invoice. Configuration: No business value introduced by this item.
- **H10 — Dual tariff and transparent monthly bill** (Launch; Partial). Remaining: Time-qualified tariff splits and bill UI; supplied rates must be approved. Configuration: Current: tariffs; proposed: period tariff rules
- **H11 — Low credit percentage, zero and restored allowance loop** (Launch; Partial). Remaining: Configurable percentage reference; qualified local cutoff/restore receipts and user warnings. Configuration: Current: LOW_CREDIT_WARNING_MWH; proposed: percentage basis
- **H12 — Days-left estimate and reminders** (Launch; Partial). Remaining: Configured measured-coverage pace estimate added locally; policy approval, dedicated administrative reminder actions and real Auth/schema concurrency remain. Configuration: Pace coverage/freshness policy unset; reminder policy unimplemented

## I. Shared housing with a central meter

- **I01 — Building/room creation and existing central meter setup** (Launch; Built). Remaining: Physical meter/room mapping and provider acceptance. Configuration: No business value introduced by this item.
- **I02 — Independent tenant purchases and own-room measured debit** (Launch; Built). Remaining: Live central meter prepaid reconciliation; each payer funds its own device, not a landlord resale wallet. Configuration: No business value introduced by this item.
- **I03 — Room invitation and scoped occupancy** (Launch; Built). Remaining: Current handover authority/accounting changes need final regression. Configuration: No business value introduced by this item.
- **I04 — Resident transfer, viewer revoke and settled balance guard** (Launch; Partial). Remaining: Finish qualified handover/late usage handling, disputed legacy balances and physical release receipts. Configuration: No business value introduced by this item.
- **I05 — Central supply credit versus tenant liability ledger** (Launch; Missing). Remaining: Source-backed physical meter balance, room credit totals and supply shortfall view. Configuration: Proposed: central balance adapter and ledger rules
- **I06 — Aligned central-versus-room energy reconciliation** (Launch; Partial). Remaining: Qualified comparisons and an immutable residual evidence register are built; a residual is not a financial charge. Physical topology qualification, approved unaccounted-energy settlement and source/utility adapters remain open. Configuration: Current: reconciliation.max_gap_ms; reconciliation.boundary_skew_ms; reconciliation.tolerance_bps (unset until approved)
- **I07 — Neutral building shortfall alert** (Launch; Missing). Remaining: Notify participants with measured source and coverage; no room accusation. Configuration: Proposed: shortfall/coverage alert rules
- **I08 — Optional joint purchase allocation** (Launch; Partial). Remaining: Optional actual-vend gift sharing and held-credit resolution are implemented: durable attestation/review, independent finance claim/handoff, immutable proposals, own-account decisions from every original/new/prior affected party, scope/amount rechecks and exact reviewed release. Existing allowances are never transferred. Complete stable receipt/review pagination and own-account CSV export are implemented. Refunds/no-consent adjudication and live merchant/hardware acceptance remain. Configuration: No business value introduced by this item.
- **I09 — Generator contribution sharing** (Deferred; Missing). Remaining: Approved participant allocation, fuel evidence, contribution ledger and visible consent. Configuration: Proposed: generator allocation policy

## J. No-meter pooled settlement

- **J01 — Whole-building and per-room measurement view** (Launch; Missing). Remaining: Qualified upstream measurement, topology and scoped totals with coverage. Configuration: Proposed: no-meter building mode
- **J02 — Provisional self-loading price formula** (Launch; Missing). Remaining: Use actual bill/qualified energy inputs, confidence, correction date and pass-through explanation. Configuration: Proposed: approved formula parameters; no hidden margin
- **J03 — Running balance and per-bill settlement modes** (Launch; Missing). Remaining: Both ledgers/views, versioned per-building mode and transition rules. Configuration: Proposed: building.settlement_mode
- **J04 — Pooled contributions versus utility amount due** (Launch; Missing). Remaining: Bounded participant funding, deadline, liability, shortfall and receipt states. Configuration: Proposed: pooled custody and contribution rules
- **J05 — Human utility payment and evidence confirmation** (Launch; Missing). Remaining: Landlord external payment, evidence review and exact settlement; no assumed automated NEPA API. Configuration: Proposed: evidence/approval rules
- **J06 — Price correction and disputed allocation** (Launch; Missing). Remaining: No silent retroactive debit; attributable adjustment proposal and agreed allocation. Configuration: Proposed: correction and dispute rules
- **J07 — Upstream actuator option and bypass limits** (Launch; Missing). Remaining: Capabilities must describe physical control; a pole sensor is not a utility meter or cutoff. Configuration: Qualified hardware + approved settlement policy

## K. Signals, reconciliation and investigation

- **K01 — Authenticated tamper/protection log and packet evidence** (Launch; Built). Remaining: Physical source acceptance; signed symptoms never prove theft. Configuration: No business value introduced by this item.
- **K02 — Resident/utility scoped review and inspection handoff** (Launch; Built). Remaining: Signed-signal and persistent-building-difference review paths are implemented. Physical field findings, authority/contract acceptance and full closed-case evidence policy remain external. Configuration: No business value introduced by this item.
- **K03 — Reading hash chain and integrity surface** (Launch; Partial). Remaining: Scoped chain pages with cross-page link checks are implemented, without a whole-chain verdict. Independent anchoring, report integration and live Auth/device acceptance remain. Configuration: No business value introduced by this item.
- **K04 — Topology chain with aligned numbers/coverage** (Launch; Partial). Remaining: Qualified building incoming/branch values and evidence are implemented. Full transformer/pole/building/room chain, source provisioning and multi-level break visualisation remain unimplemented. Configuration: Proposed: topology, sampling and coverage rules
- **K05 — Persistent drift confirmation engine** (Launch; Built). Remaining: Qualified building drift review, owner opt-in, worker catch-up, scoped utility notices, claimed support inspection and closure/reopen paths are implemented. Physical sensor/wiring qualification and live utility/provider acceptance remain external; wider topology chain is tracked under K04. Configuration: Current: reconciliation.consecutive_windows; reconciliation.collection_delay_ms; scoped comparison rules
- **K06 — Relay/current and zero-balance correlation** (Launch; Missing). Remaining: Qualified feedback/current/time alignment; missing source stays unknown. Configuration: Proposed: correlation noise floors/persistence
- **K07 — Partial bypass and neighbour-pattern review** (Launch; Missing). Remaining: Validated statistical flags, no suspect naming, contested period and inspection flow. Configuration: Proposed: minimum history and anomaly thresholds
- **K08 — Enclosure/clamp removal/loose-contact signals** (Launch; Partial). Remaining: Actual fitted sensors/classifier qualification; no inference from ordinary zero load alone. Configuration: Qualified sensor manifest
- **K09 — Cell-tower relocation and SIM provider anomalies** (Launch; Missing). Remaining: Signed modem baseline/provider webhook, confirmation, step-up reset and owner/ops view; tower handover alone is not theft. Configuration: Proposed: relocation confirmation and telco adapter
- **K10 — Ranked inspection evidence and disputed shortfall** (Launch; Missing). Remaining: Evidence-ranked reasons, scoped visibility, agreed loss allocation and no punitive cutoff. Configuration: Proposed: loss allocation requires explicit agreement
- **K11 — Neutral public/community alert policy** (Deferred; Missing). Remaining: Privacy-safe aggregation and review/abuse handling; room naming remains disabled pending an explicit policy decision. Configuration: Proposed: public disclosure controls

## L. Reports and verified records

- **L01 — Signed immutable completed-period measurement snapshot** (Launch; Built). Remaining: Production signing key custody and hardware-derived evidence acceptance. Configuration: Current: REPORT_SIGNING_KEY_FILE
- **L02 — CSV, signed JSON evidence and independent verification** (Launch; Built). Remaining: Consumer must establish issuer key trust independently of embedded key. Configuration: No business value introduced by this item.
- **L03 — Local QR, seven-day share, expiry and revoke** (Launch; Built). Remaining: Configurable approved lifetime; printed/downloaded copies cannot be recalled. Configuration: Proposed: reports.link_lifetime
- **L04 — Print/save PDF with qualification and QA provenance** (Launch; Built). Remaining: Manual browser export acceptance on supported devices. Configuration: No business value introduced by this item.
- **L05 — Scheduled report delivery** (Launch; Built). Remaining: Private monthly signed summaries, partial first period after opt-in, issue-once worker, scope-change pause, retry, CSV/history and consent-aware notices are implemented. Verify actual deployed worker, signer and external optional delivery; signature is not metrology certification. Configuration: Current: REPORT_SCHEDULER_BATCH_SIZE; REPORT_SCHEDULER_TICK_SECONDS; REPORT_SIGNING_KEY_FILE; per-device opt-in and channel preferences
- **L06 — Verified payment-and-usage record page** (Launch; Missing). Remaining: Own verified records only, purpose-named revocable consent and signed export. Configuration: Proposed: verified-record sharing purposes
- **L07 — Upstream alignment and chain evidence in report** (Launch; Partial). Remaining: Actual reconciled chain numbers/status and source qualification; never fabricate verification. Configuration: No business value introduced by this item.

## M. Disputes and resolution

- **M01 — Scoped dispute records, finance review and immutable bill evidence** (Launch; Built). Remaining: Production workflow acceptance; no monetary adjustment is implied by case closure. Configuration: No business value introduced by this item.
- **M02 — Meeting Mode** (Launch; Built). Remaining: Accessibility/real-user acceptance; preserve disputed scope. Configuration: No business value introduced by this item.
- **M03 — Automatic measured-period evidence attachment** (Launch; Missing). Remaining: Attach reports/readings/quality and source provenance at case creation. Configuration: No business value introduced by this item.
- **M04 — Contest allocation without power consequences** (Launch; Partial). Remaining: Durable disputed-amount hold and scoped review; no rent/punitive restriction. Configuration: Proposed: dispute allocation rules
- **M05 — Propose/counter/accept instalment plan** (Launch; Missing). Remaining: Versioned agreement, instalment schedule, payment linking, fulfilled/missed states and audit. Configuration: Proposed: agreement/cadence limits
- **M06 — Agreed corrections, refunds and evidence exports** (Launch; Partial). Remaining: Reviewed balanced monetary reversals and evidence pack export; never rewrite ledgers. Configuration: No business value introduced by this item.

## N. Notifications and sensory experience

- **N01 — Canonical recorded event bus and presentation** (Launch; Built). Remaining: Expand catalogue only with genuine data-layer event sources. Configuration: No business value introduced by this item.
- **N02 — Opt-in sound/haptics, mute, volume and quiet hours** (Launch; Built). Remaining: Actual browser/OS/handset acceptance. Configuration: Current: per-user sensory preferences
- **N03 — Acknowledge/snooze/history and delivery honesty** (Launch; Built). Remaining: Complete filter chips/deep links, accessible badge counts and escalation policy. Configuration: No business value introduced by this item.
- **N04 — In-app, Web Push and OneSignal push** (Launch; Built). Remaining: Live provider/browser delivery and OneSignal feedback acceptance. Configuration: Current: WEB_PUSH_*, VAPID_*, ONESIGNAL_*
- **N05 — SMS notifications and uncertainty-safe dispatch** (Launch; Built). Remaining: Live sender, consent and handset acceptance. Configuration: Current: SMS provider settings
- **N06 — Resend to OneSignal email routing and quota** (Launch; Built). Remaining: Live providers/inbox acceptance; owner chose 100/day, provider boundaries remain explicit. Configuration: Current: RESEND_DAILY_EMAIL_LIMIT; RESEND_MONTHLY_EMAIL_LIMIT; ONESIGNAL_EMAIL_ENABLED
- **N07 — Signed email feedback, suppression and reconciliation** (Launch; Built). Remaining: Live callback delivery and OneSignal-specific delivery feedback. Configuration: Current: provider signing/encryption keys
- **N08 — Automatic region/owing/category staff audience** (Launch; Built). Remaining: More scoped categories/coverage and deployed sender acceptance. Configuration: Current: service area membership and notice grants
- **N09 — Full event catalogue and expiry/clear/escalation rules** (Launch; Partial). Remaining: Budget/schedule/overload/reconciliation/SIM/retention events and configurable lifecycle. Configuration: Proposed: notification policies

## O. Public site, help and access

- **O01 — Home, how-it-works, audience and device pages** (Launch; Built). Remaining: Approved story/images/product facts and concise feature availability copy. Configuration: No business value introduced by this item.
- **O02 — Plans and hardware-required/available disclosures** (Launch; Partial). Remaining: Wire configured products/entitlements; do not sell unimplemented features. Configuration: Proposed: approved plan catalogue
- **O03 — Anonymous meter validation with masked identity** (Launch; Built). Remaining: Live provider acceptance. Full customer name/address is not exposed anonymously despite source example. Configuration: No business value introduced by this item.
- **O04 — Connection help and service connectivity test** (Launch; Partial). Remaining: Browser/API check and an optional account-scoped last device contact lookup are implemented. Current device/supply diagnostics and deployed proxy/API acceptance remain unverified. Configuration: No business value introduced by this item.
- **O05 — Installation, safety, glossary and FAQ help** (Launch; Partial). Remaining: Public readings glossary and installation link are implemented. Approved electrical safety copy and qualified device-specific installation instructions remain outstanding. Configuration: No business value introduced by this item.
- **O06 — Support requests, replies and electrical emergency notice** (Launch; Built). Remaining: Attachments, SLA/escalation rules and deployed delivery. Configuration: Proposed: support SLA
- **O07 — Hardware/IR installation request and cancellation** (Launch; Partial). Remaining: Scheduling, installer contact, retrofit type, warranty and completion flow. Configuration: Proposed: hardware order catalogue and warranty policy
- **O08 — Public device view with deliberate payment destination** (Launch; Built). Remaining: Printed device QR, approved publication policy and no personal history/tamper leakage. Configuration: No business value introduced by this item.
- **O09 — Legal pages, footer and data-rights requests** (Launch; Partial). Remaining: Approved final legal copy, retention/export/deletion workflow. Configuration: Proposed: legal and retention rules
- **O10 — Isolated interactive walkthrough and screenshots** (Launch; Built). Remaining: Retain separately from real review accounts; never treat sample readings as physical evidence. Configuration: No business value introduced by this item.

## P. Access, consent and personal settings

- **P01 — Family viewer and expiring guest management** (Launch; Built). Remaining: Live account acceptance; preserve read-only finance/control boundaries. Configuration: No business value introduced by this item.
- **P02 — Viewer grant floor, expiry/revoke and resident authority** (Launch; Built). Remaining: Current occupied-room authority changes need final browser regression. Configuration: No business value introduced by this item.
- **P03 — Viewer read/access audit** (Launch; Built). Remaining: Device-authorized shared reads now record route patterns and granting-resident scope once per request; current residents can page through requests for grants they issued. Query values/credentials are excluded. Live privacy/retention acceptance remains; this is request evidence, not human-view counting. Configuration: Current: immutable audit_log; resident-scoped paginated access history
- **P04 — Unified consent centre** (Launch; Partial). Remaining: Own legal acceptances, audited channel changes, optional-channel withdrawal, shared-viewing inventory and recipient self-revocation are built. Purpose-specific analytics/verified-record sharing remains unimplemented; issued viewing grants are managed on each device. Configuration: Proposed: consent purposes and disclosure versions
- **P05 — Personal profile and source-aware settings** (Launch; Built). Remaining: Complete missing source/policy links without changing approved navigation. Configuration: No business value introduced by this item.
- **P06 — Language and cosmetic dark-mode choice** (Deferred; Missing). Remaining: Localisation and optional theme, preserving approved green default. Configuration: Proposed: enabled locales/theme preference
- **P07 — PWA install/offline shell and reconnect honesty** (Launch; Built). Remaining: Deployed install/browser push acceptance; never cache private account data in shared offline assets. Configuration: No business value introduced by this item.
- **P08 — Account export/retention/deletion requests** (Launch; Missing). Remaining: Verified request, retention/legal holds and auditable fulfilment. Configuration: Proposed: approved retention and deletion rules

## Q. Landlord and property management

- **Q01 — Building list and per-room measured monitoring** (Launch; Built). Remaining: Physical source and occupancy acceptance. Configuration: No business value introduced by this item.
- **Q02 — Attention-sorted rooms, collections/owed indicators** (Launch; Partial). Remaining: Use appropriate bill data; do not reveal private tenant wallet or invent debt. Configuration: No business value introduced by this item.
- **Q03 — Tenant assignment, invites and transfer** (Launch; Partial). Remaining: Current resident authority, pending usage and automation clearance guards are WIP locally tested. Configuration: No business value introduced by this item.
- **Q04 — Administrative reminders and recharge on behalf** (Launch; Partial). Remaining: Dedicated clear actions; pass-through only; tenant scope maintained. Configuration: No business value introduced by this item.
- **Q05 — Building integrity and inspection list** (Launch; Missing). Remaining: Aligned totals, gap trace, supply-vs-liability and evidence-ranked inspection. Configuration: No business value introduced by this item.
- **Q06 — Landlord audit/export and scoped usage reports** (Launch; Partial). Remaining: Separate authorised aggregate reports from public sharing of a tenant’s private device report. Configuration: No business value introduced by this item.
- **Q07 — Multi-property portfolio summaries** (Deferred; Partial). Remaining: Actual portfolio aggregates/switcher; no landlord electricity-resale revenue. Configuration: Proposed: portfolio availability
- **Q08 — Building alert thresholds and maintenance bulk workflow** (Launch; Missing). Remaining: Scoped threshold editor, notice/consent and per-room actuation receipts. Configuration: Proposed: building alert/maintenance policies

## R. Installer and safe commissioning

- **R01 — Assigned jobs and versioned field workflow** (Launch; Built). Remaining: Live field/evidence acceptance; completion is not proof of calibrated hardware. Configuration: No business value introduced by this item.
- **R02 — BLE/local setup transport adapter** (Launch; Missing). Remaining: Secure pairing, identity, uplink/peer settings, bootstrap and recoverable installation flow. Configuration: Proposed: qualified provisioning transport
- **R03 — Signal/sensor/clock/relay diagnostic receipts** (Launch; Partial). Remaining: Actual on-device tests and diagnostic UI; never fabricated pass lamps. Configuration: Qualified sensor/actuator adapters
- **R04 — Signed physical safety checklist** (Launch; Missing). Remaining: PPE, tools, qualified electrician, de-energisation confirmation and immutable sign-off before commissioning. Configuration: Proposed: checklist/disclosure versions
- **R05 — Commissioning and first authenticated online confirmation** (Launch; Partial). Remaining: Qualified diagnostics + safety + scope approval; heartbeat alone cannot certify a safe install. Configuration: No business value introduced by this item.
- **R06 — Network path setup and visible support facts** (Launch; Partial). Remaining: Actual ESP-NOW peer/RS485 bus/GSM adapter setup and UI. Configuration: Proposed: per-device uplink/peer config
- **R07 — Retrofit installation, training and verification** (Launch; Partial). Remaining: Retrofit job type, qualification record and hardware acceptance. Configuration: Proposed: training requirements
- **R08 — Installer earnings and payout-trigger records** (Deferred; Missing). Remaining: Approved payable ledger only after configured verified prerequisites; no payment on a random heartbeat. Configuration: Proposed: payout rules

## S. Payment/provider and non-smartphone channels

- **S01 — Provider adapter boundary and allowlisted utilities** (Launch; Built). Remaining: Complete supported providers without fake success fallbacks. Configuration: Current: provider URLs/credentials/catalogue
- **S02 — Additional OPay/Flutterwave channels** (Deferred; Missing). Remaining: Verified initialization/callback/requery/refund adapters and configuration. Configuration: Proposed: enabled payment providers
- **S03 — USSD Buy Units and tier-aware Check Balance** (Deferred; Missing). Remaining: Provider adapter, session state/PIN rules, idempotent payment and SMS response. Configuration: Proposed: approved shortcode/provider; do not advertise an unallocated code
- **S04 — Bank transfer with attributable device reference** (Launch; Partial). Remaining: Actual provider-issued bank details and reference reconciliation; no fabricated account number. Configuration: No business value introduced by this item.
- **S05 — Manufacturer meter balance/control adapters** (Deferred; Missing). Remaining: Per-manufacturer interface, authorised contract/key handling and genuine result states. Configuration: Proposed: approved meter adapters
- **S06 — IR supported-meter reading and setup** (Launch; Partial). Remaining: Qualified optical protocol/reader HAL and source-aware meter history. Configuration: Proposed: supported meter models
- **S07 — Manual meter reading with photo provenance** (Launch; Partial). Remaining: Owner-only manual entry and cursor-paged labelled history are implemented with idempotent retry and a paired-reader guard. Photo provenance, dispute/report propagation, pairing concurrency and live Auth/reader acceptance remain. Configuration: No business value introduced by this item.
- **S08 — Meter linking states and no-live-balance honesty** (Launch; Built). Remaining: Provider/reader physical acceptance; account validation is not optical connectivity. Configuration: No business value introduced by this item.

## T. Utility and NEPA workspace

- **T01 — Provisioned role, membership and contracted device scope** (Launch; Built). Remaining: Live scope/contract acceptance; no self-assigned utility role. Configuration: No business value introduced by this item.
- **T02 — Scoped signal queue and review requests** (Launch; Built). Remaining: Extend region aggregates and consent-gated drill-down; keep customer identity excluded by default. Configuration: No business value introduced by this item.
- **T03 — Reviewed utility service messages and audience history** (Launch; Built). Remaining: Real sender/contract/customer opt-in acceptance. Configuration: No business value introduced by this item.
- **T04 — Regional aggregate supply and consumption overview** (Launch; Missing). Remaining: Transformer/pole totals, coverage and privacy-safe comparisons. Configuration: Proposed: region scope and privacy thresholds
- **T05 — Utility-control consent centre and named capabilities** (Launch; Stub). Remaining: Explicit per-organisation consent, revoke, disclosures and one hardened command entry path. Configuration: Proposed: utility control grant/contract rules
- **T06 — Consent-bound individual utility commands** (Launch; Missing). Remaining: Staff step-up, capability/contract/consent checks, immediate customer notice, signed receipt and blocked-attempt audit. Configuration: Proposed: approved utility command policies
- **T07 — Utility bill generation and consumed-data verification badge** (Launch; Missing). Remaining: Source-backed bill marker and evidence the utility actually consumed data; no theoretical verified badge. Configuration: Proposed: billing integration adapter
- **T08 — Disconnection list report only** (Launch; Missing). Remaining: Overdue/region filters, review/download/audit; no bulk disconnect action. Configuration: Proposed: reviewed report thresholds
- **T09 — Every utility view/export and blocked action audit** (Launch; Partial). Remaining: Extend audit to all new scoped aggregate, bill, export and command handlers. Configuration: No business value introduced by this item.

## U. Internal operations panels A–M

- **U01 — A Fleet/contact/qualification/profile/firmware views** (Launch; Partial). Remaining: Map, lifecycle/batch, firmware distribution and outage frequency. Configuration: Proposed: fleet retention and map privacy
- **U02 — A Reported modem counters, RSSI and observed traffic** (Launch; Built). Remaining: Production GSM HAL; carrier-plan cap/billing adapter. Stored JSON size is not SIM traffic. Configuration: No business value introduced by this item.
- **U03 — B Alert/tamper queue, response time and false positives** (Launch; Partial). Remaining: Scoped cross-fleet feed, review outcomes, device completeness score and response metrics. Configuration: Proposed: incident SLA and completeness rules
- **U04 — C Onboarding and basic adoption** (Launch; Partial). Remaining: Time-series cohort adoption and tier movement from genuine data. Configuration: No business value introduced by this item.
- **U05 — C Acquisition attribution/CAC/leaderboards** (Deferred; Missing). Remaining: Requires explicit attribution, spend sources and approved programmes. Configuration: Proposed: attribution/spend/payout sources
- **U06 — D Reconciliation and outstanding wallet liability** (Launch; Partial). Remaining: Exact liability/revenue summaries and discrepancy cases; no invented financial metrics. Configuration: No business value introduced by this item.
- **U07 — D Burn/runway/payback economics** (Deferred; Missing). Remaining: Approved external finance/cost sources and definitions. Configuration: Proposed: finance inputs
- **U08 — E Support/dispute metrics and review ownership** (Launch; Partial). Remaining: Resolution-time and deployment-type summaries; existing case workflow retained. Configuration: No business value introduced by this item.
- **U09 — F Error, communication, webhook and OTA exceptions** (Launch; Partial). Remaining: Successful Paystack event payloads are minimised in application/database writes and historical rows, with original digests retained. Unified sanitised exception records and operator resolution UI remain open. Configuration: Proposed: error retention/redaction rules
- **U10 — G Compliance statuses, evidence and expiry warnings** (Launch; Missing). Remaining: Track data protection, STS, pole access, utility agreements and next action; never claim certification. Configuration: Proposed: compliance requirements and warning intervals
- **U11 — H Field dispatch, diagnostics, RMA and decommission** (Launch; Partial). Remaining: Complete lifecycle/decommission and documented safety/commissioning prerequisites. Configuration: No business value introduced by this item.
- **U12 — I Inventory, suppliers and re-costing** (Deferred; Missing). Remaining: Stock ledger, reorder alerts, suppliers/lead times and approved cost inputs. Configuration: Proposed: stock/reorder/pricing inputs
- **U13 — J Real feature/rules editor** (Launch; Missing). Remaining: Typed global/tier/building/organisation controls, effective versions and rollback; see B. Configuration: Proposed: business_rules
- **U14 — K Staff access/export audit** (Launch; Partial). Remaining: Cover every staff read/export and add a scoped query/export UI. Configuration: Proposed: access audit retention
- **U15 — L Regional expansion tracker** (Deferred; Missing). Remaining: Region adoption, tariff differences and relationship records. Configuration: Proposed: regional records
- **U16 — M Vendor/partner/contractor tracker** (Deferred; Missing). Remaining: Telco/payment/contractor status and caps; evidence-backed portfolio view. Configuration: Proposed: contract/partner records
- **U17 — Reviewed manual pilot allocation tools** (Launch; Missing). Remaining: Balanced attributable QA/pilot adjustments separated from real-money vending, permissions, reason and audit. Configuration: Proposed: adjustment approval policy

## V. Agents, referrers and commercial payouts

- **V01 — Enabled-role applications and referral code issuance** (Deferred; Stub). Remaining: No live referral implementation; role flags and approval workflow required. Configuration: Proposed: role.agent.*; role.referrer.*
- **V02 — Attributable signups and conversion funnel** (Deferred; Missing). Remaining: Persist invite/code attribution with abuse controls and source-qualified conversions. Configuration: Proposed: attribution and qualification rules
- **V03 — Accrued versus paid commission ledger** (Deferred; Stub). Remaining: Rule-version snapshots, reversals and balanced payable accounting. Configuration: Proposed: payout amounts/currency/hold/effective dates
- **V04 — Scheduled payable review and disbursement** (Deferred; Missing). Remaining: Weekly/monthly configurable batches, approved beneficiary, provider reconciliation and audit. Configuration: Proposed: payout.schedule; provider credentials
- **V05 — Installer/agent/referrer dashboards and earnings** (Deferred; Partial). Remaining: Only installer jobs work today; role-specific programme pages remain deferred. Configuration: No business value introduced by this item.

## W. Evidence-backed insights and recommendations

- **W01 — Bill forecast and confidence/coverage** (Deferred; Missing). Remaining: Current approved tariff plus sufficiently complete measured history; labelled estimate. Configuration: Proposed: minimum history and forecast rules
- **W02 — Pattern-study heat map and habits** (Deferred; Missing). Remaining: Qualified 24x7 usage aggregation with honest gaps. Configuration: Proposed: period/history rules
- **W03 — Appliance fingerprints with confidence** (Deferred; Missing). Remaining: Validated model/source hardware; no appliance guesses as facts. Configuration: Proposed: approved model versions and thresholds
- **W04 — Qualified power factor** (Deferred; Partial). Remaining: Uplink/storage/profile capability and UI require simultaneous calibrated V/I data. Configuration: No business value introduced by this item.
- **W05 — Under-supply credit statement estimate** (Deferred; Missing). Remaining: Qualified outage hours plus approved method; not an entitled utility refund. Configuration: Proposed: estimate methodology and tariff source
- **W06 — Anonymous same-pole peer comparison** (Deferred; Missing). Remaining: Server aggregates, cohort/quality minimum, distribution, own marker and period views. Configuration: Proposed: privacy/comparability thresholds
- **W07 — Alignment score, not accuracy certification** (Deferred; Missing). Remaining: Aligned upstream evidence and coverage; score must not be marketed as electrical accuracy. Configuration: Proposed: calibration-approved scoring rules
- **W08 — Dismissible savings recommendations** (Deferred; Missing). Remaining: Source-backed kWh/naira estimates and persisted dismiss state. Configuration: Proposed: recommendation policy
- **W09 — Advanced model adapter with simple fallback** (Deferred; Missing). Remaining: Same API, model version/confidence and history-based fallback; no fabricated output. Configuration: Proposed: model rollout and validation policy

## X. Organisation and white-label scaling

- **X01 — Organisation branding lookup** (Deferred; Partial). Remaining: Load-time subdomain branding is not wired into every shell. Configuration: No business value introduced by this item.
- **X02 — Scoped organisation administrator console** (Deferred; Stub). Remaining: Provisioned organisation admins, branding/plan editing and scoped ops. Configuration: No business value introduced by this item.
- **X03 — Organisation isolation across all data** (Deferred; Missing). Remaining: Explicit organisation keys, scoped API/RLS, migration and cross-organisation adversarial tests. Configuration: No business value introduced by this item.
- **X04 — SmartClamp Socket/accessory role** (Deferred; Missing). Remaining: Real approved hardware profile, registration/readings/control path and manufacturer acceptance. Configuration: Proposed: accessory capability flags

## Y. Water and gas later additions

- **Y01 — Provider adapters and payment-only utility selector** (Deferred; Stub). Remaining: Actual provider validation/vending adapters; default disabled. Configuration: Proposed: utility enable flags and approved providers
- **Y02 — Source-aware per-utility wallet/history/disputes** (Deferred; Missing). Remaining: Payment-only fields, utility-specific units and approved fees. Configuration: Proposed: utility-specific pricing/fee rules
- **Y03 — Multi-utility tabs without electrical instruments** (Deferred; Missing). Remaining: Show only linked/enabled utilities; no voltage/relay/tamper invention for water/gas. Configuration: No business value introduced by this item.

## Z. Launch, QA, deployment and truthful review

- **Z01 — External migrations and immutable checksums** (Launch; Partial). Remaining: Owner reports 001–039 externally verified. Pending development migrations stay local until one final bundle. Configuration: No business value introduced by this item.
- **Z02 — Browser sequence privilege fix** (Launch; Partial). Remaining: Locally tested; include in final consolidated migration, not the other chat’s conflicting draft 040. Configuration: No business value introduced by this item.
- **Z03 — Live Auth/SMTP/Google/SMS and redirect configuration** (Launch; Partial). Remaining: Other chat reports SMTP unset, Google/phone disabled, localhost Site URL and no redirects; configure approved deployment values. Configuration: No business value introduced by this item.
- **Z04 — Backend database TLS/API/worker and preview access** (Launch; Partial). Remaining: Production API/worker credentials, health and routing unverified; protected Vercel preview prevents user testing. Configuration: No business value introduced by this item.
- **Z05 — Real ESP production HAL and hardware acceptance** (Launch; Missing). Remaining: Approved BOM/pins, sensing, actuator feedback, GSM, RS485/ESP-NOW, BLE and outage persistence; native libraries are not complete firmware. Configuration: Qualified hardware configuration
- **Z06 — OTA signed artifacts, staged rollout and rollback** (Launch; Partial). Remaining: Direct Wi-Fi commissioning path exists; actual GSM/relayed resumable OTA and physical rollback qualification remain. Configuration: No business value introduced by this item.
- **Z07 — Isolated simulator and full-loop review data** (Launch; Partial). Remaining: Real connected review accounts need safe data/environment isolation and secure admin access; no silent fake production readings. Configuration: No business value introduced by this item.
- **Z08 — Viewport, accessibility, keyboard and reduced-motion QA** (Launch; Partial). Remaining: Repeat relevant final journeys at 390/768/1440; no blanket pass for untouched screens. Configuration: No business value introduced by this item.
- **Z09 — Configuration/provisioning and one final launch handoff** (Launch; Partial). Remaining: Final exact environment/settings/SQL/account/provider/hardware checklist after implementation; no repeated interim SQL requests. Configuration: No business value introduced by this item.
- **Z10 — Backups, rollback/recovery and data-rights operations** (Launch; Partial). Remaining: Document/verify database restore, provider uncertainty, key rotation and operational runbooks. Configuration: Proposed: backup/retention and recovery policies
- **Z11 — Security invariants and launch scope enforcement** (Launch; Partial). Remaining: Finish review of every new flow; cryptographic checks and physical rated limits are not arbitrary editable business rules. Configuration: No business value introduced by this item.

