# Subscription review groundwork — 3 December 2026

Private plan review checks approved global monthly prices, discounts and grace against a configured provider plan’s code, ID, amount, NGN currency and interval. It freezes a quote with account-bound idempotency, expiry and immutable SQL protection. Missing values, mismatches and configuration changes fail before any payment. Provider calls run outside SQL transactions; bounded attempts include upstream failures.

This is groundwork, not completed billing. No subscription checkout, mandate, entitlement, electricity credit or external payment is created; responses explicitly keep checkout unavailable. Regional/organisation account offers are not inferred from a first device. Consumer UI remains gated until the full lifecycle exists.

Proof: full real PostgreSQL/Auth API suite 124 tests, 123 passed and one SMTP-only skip. Five focused tests passed, including provider-shaped HTTP fixtures for three cadences, account isolation/replay, amount/currency/interval/code/ID mismatch, settings changes during provider read, attempt limits and immutable quote protection. Tool suite 12 tests: ten passed, two remote-management checks skipped. Actual live merchant acceptance was not performed. No front-end component changed, no new browser pass is claimed for this backend-only layer.

Sources reviewed: https://paystack.com/docs/api/subscription/ and https://paystack.com/docs/payments/recurring-charges/ . No remote SQL, genuine charge or manual publication.
