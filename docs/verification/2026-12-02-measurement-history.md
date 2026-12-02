# Measurement history — 2 December 2026

Implemented stable, bounded observation pagination and optional inclusive/exclusive epoch-millisecond date bounds. The UI translates calendar dates using Lagos time. Charts and exact tables show only the loaded page; cumulative counters are not period consumption. Unknown timestamps remain unknown and cannot be assigned to a requested date interval.

Pagination binds the device/date filters, uses observation time plus UUID ordering and a received-at cutoff. Later backfill appears on a fresh traversal, not inserted into an existing one. Every page independently checks current resource access and occupancy/viewer privacy floors; an opaque cursor is never authority.

Verification: full real PostgreSQL/GoTrue API suite 107 tests, 106 passed and one SMTP-only skip. Two dedicated API tests cover equal/unknown timestamps, duplicate-free traversal, late arrivals, bounds, invalid/reused cursors and revoked viewers. Initial viewer-fixture insertion omitted its required added_by field; corrected fixture passed. Production Next.js build, TypeScript and foundation checks passed. Four browser journeys passed: real history pagination over 105 signed QA observations, empty date range, exact records and widths 390/768/1440; existing refresh, transport-failure and throttle-recovery journeys also passed.

No new SQL, prices, payments, physical switching or manual publication in this batch. The preceding authentication checkpoint introduced locally tested migration 047. Zoom/brush, equal-period usage comparison and event links remain open; this is not complete historical analytics or deployment acceptance.
