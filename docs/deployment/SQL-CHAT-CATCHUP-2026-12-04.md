# Give this to the Supabase/SQL chat — current checkpoint through 057

057 is a single partial lookup index for the new resident-scoped viewer-access history. It adds no table, grant or mutable audit behavior. Prior migration files are unchanged. Reconcile the live ledger; do not rerun already applied SQL.

The owner requested SQL backlog catch-up on 4 December 2026, superseding the older wait-for-final-handoff note. This is a schema/runtime check, not proof every launch feature is built.

> Repository: https://github.com/canibless01/Smart-Clamp.git. Use branch `ui-revamp`. SQL source checkpoint: latest pushed `ui-revamp` containing `057_viewer_access_audit_index.sql`. Target only project `fmjzskjkvdbffwkiujnu` / https://fmjzskjkvdbffwkiujnu.supabase.co. Compare the actual live migration ledger and receipt with `docs/deployment/migrations-through-057.json`. There are 57 expected migrations. The latest receipt reported in this chat was through 039, but do not assume it is still the live level. Apply only missing migrations with matching hashes through 057; no reset, no reapplication of matching entries, no touching Greens or another project. Stop and report unknown migrations/checksum drift. Do not replace this branch’s 040 transport migration with the earlier draft 040 sequence revoke; the sequence fix here is 042.
>
> Read `docs/deployment/SUPABASE-fmjzskjkvdbffwkiujnu.md`, use `tools/supabase_migrate.py --project-ref fmjzskjkvdbffwkiujnu --check`, then `--apply --receipt <private output path>` when only expected missing entries remain. Alternatively use the reviewed `docs/deployment/fmjzskjkvdbffwkiujnu-bootstrap.sql` in this exact project. The bundle tracks hashes, skips matching entries and refuses unknown/untracked state. On an uncertain mutation result, inspect/check before retrying. Verify all 57 live hashes after execution.
>
> Verify RLS on every application table, anon/authenticated table and sequence privileges, own-profile/own-notification isolation, enabled expected triggers, constraints/FKs/uniqueness and immutable financial/proposal/consent records. Verify no unexpected SECURITY DEFINER helpers or broad browser grants. Any synthetic privilege fixtures must roll back; report persisted-row count zero. Preserve schema/data and write a sanitized receipt containing commit, all migration names/hashes, applied/skipped lists, catalog/privilege results and failures separately.
>
> Recheck Supabase Auth: actual production Site URL and callback allowlist, email/password confirmation, configured SMTP, Google OAuth, phone SMS and refresh rotation. Do not invent domains or silently enable unconfigured providers. Read the actual intended frontend `APP_ORIGIN` / API host from deployment settings if available.
>
> Report deployed `/api/v1/health` and authenticated `/api/v1/users/me/context` separately from SQL success. If Vercel protection, missing runtime variables, absent workers or inaccessible deployment prevents these, report that exact boundary. Do not count a Vercel sign-in page as app health. Do not run the isolated `apps/api/tests` fixture suite against the live database, seed unlabelled customers/credit, send real messages, charge a merchant or operate hardware. Full software tests use a disposable QA stack; real provider/hardware acceptance is separate. Do not publish the site.

## What access to supply

The linked Supabase connector must have management/SQL rights for this project. Otherwise set `SUPABASE_ACCESS_TOKEN` securely in that chat’s execution environment, or provide a privileged PostgreSQL migration `DATABASE_URL` with password and correct TLS configuration. A project URL, anon key or service-role HTTP key alone is not a SQL administration credential. Never paste secrets in chat, Git, screenshots or receipts.

For live application checks the other chat also needs the actual frontend/API URLs and access through any deployment protection, plus securely configured runtime `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `APP_ORIGIN`, proxy/origin and worker configuration. This chat cannot supply credentials that have not been provided. SQL success alone does not connect or host the application.

Return the sanitized receipt/commit and any failed check. No new SQL was introduced by the current investor-demo/readiness documentation changes; migration level remains 056.
