-- Review-only foundation. No checkout, mandate, entitlement or electricity credit is created here.
create table subscription_quotes (
 id uuid primary key,
 user_id uuid not null references profiles(id),
 request_key text not null check(length(request_key) between 1 and 128),
 request_hash text not null check(request_hash ~ '^[a-f0-9]{64}$'),
 plan subscription_tier not null check(plan<>'free'),
 cadence text not null check(cadence in('monthly','quarterly','yearly')),
 amount_kobo bigint not null check(amount_kobo>0),
 currency text not null check(currency='NGN'),
 provider_plan_code text not null check(provider_plan_code ~ '^PLN_[A-Za-z0-9]+$'),
 provider_plan_id bigint not null check(provider_plan_id>0),
 snapshot jsonb not null,
 expires_at timestamptz not null,
 created_at timestamptz not null default now(),
 unique(user_id,request_key)
);
alter table subscription_quotes enable row level security;
revoke all on subscription_quotes from public,anon,authenticated;
create index subscription_quote_attempts on audit_log(actor_id,created_at) where action='subscription_quote_review_requested';
