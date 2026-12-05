# Capability-aware electrical history — 5 December 2026

## Change and UI direction

The history page now uses the latest signed channel declaration to avoid presenting empty voltage, power and energy fields as if they are available on a current-only device. Current and voltage values are also accessible in the exact measurement-record table. Unknown declarations retain the previous full set of unknown-capable charts and are explicitly described as unknown, not proof of missing sensors.

A latest declaration is not a history of physical configurations. If any loaded record contains a value for a currently undeclared channel, that channel remains visible, including genuine zero; the note explains the distinction. Charts continue to omit invalid or untrusted-clock values while exact records retain their quality and clock labels. Supply-history and usage-comparison endpoints remain accessible because older qualified measurements may exist. None of this confirms calibration, physical capability, live telemetry or relay state.

The screen reuses the existing cards, typography, controls, trace styling and table rather than introducing a new visual language. A narrowly scoped responsive rule allows the chart heading and period controls to wrap without breaking button labels; the supply-period select uses the existing shared input class. A 390px current-only screenshot was reviewed locally: light/sage palette, familiar bottom navigation and no overlapping chart controls. The screenshot is a mocked UI fixture, not a production device. No investor-demo screens or pitch screenshots were changed.

## Local checks

- Six Playwright tests passed together: current-only history and historical channel visibility, channel-selection helper, history zoom/keyboard and scoped accessibility, two dashboard instrument quality checks, and the preceding report overlap/zero display test. UI contracts use intercepted APIs. The new history test checks no horizontal overflow and non-overlapping chart controls at widths 390, 768 and 1440, plus no serious/critical axe findings in the measurement section. Earlier selector failures were corrected to account for mobile table labels; they were test locator issues, not claimed passes.
- Production Next build and TypeScript check passed. The existing design lint currently fails on three pre-existing arrow-glyph occurrences in business settings, consent history and investor demo; those unrelated screens were not modified in this batch. No new glyphs, gradients, colours or fonts were added.
- `tools/verify.sh` passed five protocol tests, OpenAPI checks and eight native suites using the sandbox's existing OpenSSL headers/library. Tools suite: 19 passed, two isolated-PostgreSQL-dependent skips. These do not constitute a live service or physical hardware test.

Changed: `apps/web/app/history/page.tsx`, `apps/web/app/experience.css`, `apps/web/components/SupplyHistory.tsx`, `apps/web/lib/history-channels.ts`, `apps/web/tests/history-capabilities.spec.ts`, `apps/web/tests/history-channels.spec.ts`, this record and the handoff note. Other screens, firmware, APIs, providers and SQL are untouched. No migration or environment key was added; migrations remain locally through 057 and remote checksums/history have not been verified.

D10 remains Partial: this batch covers history, not an exhaustive audit of every channel-dependent surface or a qualified device acceptance. Launch counts remain 66 Built, 85 Partial, 1 Stub, 36 Missing; 36 further requirements are deferred. Production hardware, live configuration and broader launch work remain open.
