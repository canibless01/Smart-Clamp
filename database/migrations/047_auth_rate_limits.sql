-- Backend-only, keyed identifiers. No raw contact, token or IP address.
create table auth_rate_buckets (
 bucket_hash text primary key check(bucket_hash ~ '^[a-f0-9]{64}$'),
 window_start timestamptz not null,
 attempts integer not null check(attempts between 1 and 10001),
 expires_at timestamptz not null
);
create index auth_rate_expiry on auth_rate_buckets(expires_at);
alter table auth_rate_buckets enable row level security;
revoke all on auth_rate_buckets from public,anon,authenticated;
