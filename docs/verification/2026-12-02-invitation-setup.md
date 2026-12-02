# Invitation setup — 2 December 2026

Valid pending room invitations force new public signup and verified external-identity profile completion into tenant setup. The server validates unconsumed, unrevoked, unexpired tokens independently of the submitted role. Invitation signup never accepts room occupancy automatically. Explicit legal consent and explicit Join remain required. Existing trusted account roles are preserved; incompatible accounts receive an explanation rather than a silent role change.

The initiating browser retains its pending invitation through login, verification and profile completion; visible query tokens are removed on the Join page. Users can discard a pending invitation. This is not cross-device invitation persistence or an email inbox delivery guarantee.

Verification: 110 real PostgreSQL/GoTrue API tests, 109 passed and one SMTP-only skip. Three dedicated tests cover forced setup, explicit join, consent, existing-role protection and expired/revoked/consumed tokens. Production Next.js build passed. Two new real browser flows passed: invited email signup and unprofiled verified identity completion, including three viewport widths. Five existing landlord/building/history browser flows also passed. Initial browser helper failures omitted required idempotency keys and used incorrect response ID names; corrected helper passed both flows. No live Google OAuth was exercised: the provider-neutral completion route was tested with actual isolated GoTrue identities.

No new migration, external SQL, external account, charge, physical switching or manual publication. Remaining feature work is recorded in the canonical register.
