-- A changed allocation is never silently redirected. Every affected account must agree.
create table joint_allocation_reviews (
 id uuid primary key default gen_random_uuid(),
 payment_id uuid unique not null references payments(id),
 reason text not null,
 status text not null default 'open' check(status in('open','proposed','ready','declined','released')),
 assigned_to uuid references profiles(id),
 version integer not null default 1,
 meter_entry_attested_at timestamptz not null,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table joint_resolution_proposals (
 id uuid primary key default gen_random_uuid(),
 review_id uuid not null references joint_allocation_reviews(id),
 version integer not null,
 recipients jsonb not null,
 party_note text not null,
 created_by uuid not null references profiles(id),
 created_at timestamptz not null default now(),
 unique(review_id,version)
);
create table joint_resolution_parties (
 proposal_id uuid not null references joint_resolution_proposals(id),
 user_id uuid not null references profiles(id),
 primary key(proposal_id,user_id)
);
create table joint_resolution_consents (
 proposal_id uuid not null,
 user_id uuid not null,
 accepted boolean not null,
 created_at timestamptz not null default now(),
 primary key(proposal_id,user_id),
 foreign key(proposal_id,user_id) references joint_resolution_parties(proposal_id,user_id)
);
create table joint_resolution_events (
 id uuid primary key default gen_random_uuid(),
 review_id uuid not null references joint_allocation_reviews(id),
 actor_id uuid references profiles(id),
 action text not null,
 note text not null,
 created_at timestamptz not null default now()
);
alter table joint_allocation_reviews add column current_proposal_id uuid references joint_resolution_proposals(id);
alter table joint_purchase_receipts add column resolution_id uuid references joint_resolution_proposals(id);
alter table joint_allocation_reviews enable row level security;
alter table joint_resolution_proposals enable row level security;
alter table joint_resolution_parties enable row level security;
alter table joint_resolution_consents enable row level security;
alter table joint_resolution_events enable row level security;
revoke all on joint_allocation_reviews,joint_resolution_proposals,joint_resolution_parties,joint_resolution_consents,joint_resolution_events from public,anon,authenticated;
create trigger joint_proposal_immutable before update or delete on joint_resolution_proposals for each row execute function private.immutable_record();
create trigger joint_party_immutable before update or delete on joint_resolution_parties for each row execute function private.immutable_record();
create trigger joint_consent_immutable before update or delete on joint_resolution_consents for each row execute function private.immutable_record();
create trigger joint_resolution_event_immutable before update or delete on joint_resolution_events for each row execute function private.immutable_record();
create index joint_review_queue on joint_allocation_reviews(status,created_at);
