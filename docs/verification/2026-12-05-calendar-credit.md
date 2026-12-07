# Calendar history and credit pace — 5 December 2026

## Implemented, locally checked

- **D07 remains Partial.** Seven completed Lagos calendar days and six completed months use the existing measured-posting aggregation, access floor, interval containment and overlap rejection. Recorded power peak is explicitly a sample for the seven closed days, not a continuous maximum. Unknown time, crossing intervals and conflicts are not filled or prorated. Typical-hour comparison remains unimplemented. Each request has bounded period count but production performance and concurrent scope changes are not qualified.
- **H12 remains Partial.** A financial-authority-only, on-demand duration estimate divides current device wallet mWh by covered measured usage pace. Window, minimum coverage and latest-measurement freshness rules are independently scoped and unset by default; missing policy, wallet, coverage, positive pace, freshness or non-overlap yields unknown. It is not a meter balance, physical cutoff or future supply guarantee. The initial UI only loads on request. Dedicated administrative and renewal reminder workflows remain unimplemented.

## Verification and limitations

Five pure Python tests cover calculation, invalid/stale/missing inputs, configuration bounds and Lagos rollover. One disposable PostgreSQL temporary-table test exercised actual aggregation, peak and estimate queries and a measurement access floor, with authority/authentication and rule resolution mocked. Two new mocked browser tests plus four existing history/overview checks passed; the new tests check layout widths 390, 768 and 1440, unavailable policy, account access removal, coverage and unknown values. TypeScript and production build passed; `bash tools/verify.sh` passed its source, contract and native checks, and the tools suite passed 19 tests with two isolated-PostgreSQL skips. Real GoTrue/full schema/permissions and concurrency integration coverage was added but not run without the isolated QA environment; temporary tables do not prove those properties. No provider, physical hardware or deployment was tested.

Initial browser runs exposed an existing fixture missing supply-history data and an overlap caused by placing the new control inside a fixed dashboard grid; the fixture and placement were corrected. The initial browser executable also needed the existing local Chromium library path. The final targeted runs passed. No migration was added, applied or modified; historical manifest is `docs/deployment/migrations-through-057.json` and has not been independently compared with live. No live mutation, release or commercial policy change occurred.

## Next

Obtain approved pace/reminder policy and separately implement and verify reminder lifecycle, typical-hour methodology, real scope/concurrent handover tests, production query performance and hardware calibration. N09 snooze replay, B04 retention and Q04 administrative recharge/reminder actions remain outstanding. Do not infer five completed partials from this two-item increment.
