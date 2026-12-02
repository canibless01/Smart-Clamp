# Shared authentication limits — 2 December 2026

Migration 047 adds backend-only PostgreSQL counters keyed with HMAC, not raw contact/IP/token storage. API workers share atomic fixed-minute limits; rejected credentials count. Expired buckets are eligible for bounded, skip-locked cleanup. Logout remains exempt. Missing security configuration returns unavailable; no in-memory limiter fallback.

HTTP 429 carries the actual retry duration where known. Supabase throttles remain 429 instead of being mislabeled invalid credentials; a temporary throttle retains browser refresh credentials. No permanent account lockout is claimed. Default forwarded headers are ignored; optional bounded trusted-hop configuration requires a controlled ingress and blocked direct access. Fixed-window boundary bursts and host/ingress capacity require deployment acceptance.

Verification:

- Full real PostgreSQL/GoTrue API suite: 105 tests, 104 passed and one SMTP-only skip.
- Four dedicated integration tests cover cross-network contact limits, concurrent attempt enforcement, untrusted forwarded-header rejection, configured ingress, read limits, expiry/retry, missing secret and logout availability.
- Tool suite: 11 tests, nine passed and two remote-management checks skipped. Includes bounded config and provider-429 preservation.
- Three real login/refresh browser journeys passed against the production web build: access refresh/navigation, transport failure recovery and controlled HTTP 429 recovery without losing the session. The 429 case intercepts only the refresh response; sign-in and retry use actual local Auth/API.

No visual components or branding changed. No external SQL or manual publication. The consolidated target-project checksum bundle is through 047; verify the other chat’s actual receipt before applying.
