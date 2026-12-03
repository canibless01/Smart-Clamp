-- Separate platform subscriptions from electricity money/energy ledgers.
alter table subscription_quotes add constraint subscription_quote_owner unique(id,user_id);
create table platform_checkouts (
 id uuid primary key,
 user_id uuid not null references profiles(id),
 quote_id uuid unique not null,
 provider_reference text unique not null,
 email_hash text not null,
 state text not null check(state in('initializing','pending','unknown','paid','failed','needs_review')),
 checkout_url text,
 last_error text,
 next_check_at timestamptz not null default now(),
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(),
 foreign key(quote_id,user_id) references subscription_quotes(id,user_id)
);
create index platform_checkout_due on platform_checkouts(next_check_at) where state in('initializing','pending','unknown');
create table platform_accounts (
 user_id uuid primary key references profiles(id),
 quote_id uuid not null references subscription_quotes(id),
 checkout_id uuid not null references platform_checkouts(id),
 plan subscription_tier not null check(plan<>'free'),
 cadence text not null check(cadence in('monthly','quarterly','yearly')),
 customer_code text not null,
 customer_id bigint not null check(customer_id>0),
 subscription_code text unique,
 provider_status text,
 next_payment_at timestamptz,
 paid_until timestamptz not null,
 grace_days integer not null check(grace_days between 0 and 90),
 review_required boolean not null default false,
 last_error text,
 last_checked_at timestamptz,
 next_check_at timestamptz not null default now(),
 version integer not null default 1
);
create index platform_account_due on platform_accounts(next_check_at);
create table platform_charges (
 provider_reference text primary key,
 user_id uuid not null references profiles(id),
 quote_id uuid not null references subscription_quotes(id),
 amount_kobo bigint not null check(amount_kobo>0),
 currency text not null check(currency='NGN'),
 paid_at timestamptz,
 verified_at timestamptz not null default now(),
 service_start timestamptz not null,
 service_end timestamptz not null check(service_end>service_start),
 evidence_hash text not null check(evidence_hash ~ '^[a-f0-9]{64}$')
);
create trigger platform_charge_immutable before update or delete on platform_charges for each row execute function private.immutable_record();
create table platform_billing_inbox (
 body_hash text primary key,
 kind text not null,
 reference text,
 transaction_id bigint,
 subscription_code text,
 customer_code text,
 plan_id bigint,
 plan_code text,
 status text not null default 'queued' check(status in('queued','processed','unmatched')),
 attempts integer not null default 0,
 last_error text,
 next_attempt_at timestamptz not null default now(),
 received_at timestamptz not null default now()
);
create index platform_billing_inbox_due on platform_billing_inbox(next_attempt_at) where status='queued';
alter table platform_checkouts enable row level security;
alter table platform_accounts enable row level security;
alter table platform_charges enable row level security;
alter table platform_billing_inbox enable row level security;
revoke all on platform_checkouts,platform_accounts,platform_charges,platform_billing_inbox from public,anon,authenticated;
create table platform_subscription_links (
 subscription_code text primary key,
 user_id uuid not null references profiles(id),
 quote_id uuid not null references subscription_quotes(id),
 checkout_id uuid not null references platform_checkouts(id),
 customer_code text not null,
 customer_id bigint not null,
 created_at timestamptz not null default now()
);
alter table platform_subscription_links enable row level security;
revoke all on platform_subscription_links from public,anon,authenticated;
create trigger platform_subscription_link_immutable before update or delete on platform_subscription_links for each row execute function private.immutable_record();
create table platform_billing_contacts (
 email_hash text primary key check(email_hash ~ '^[a-f0-9]{64}$'),
 user_id uuid not null references profiles(id),
 created_at timestamptz not null default now()
);
alter table platform_billing_contacts enable row level security;
revoke all on platform_billing_contacts from public,anon,authenticated;
create trigger platform_billing_contact_immutable before update or delete on platform_billing_contacts for each row execute function private.immutable_record();
