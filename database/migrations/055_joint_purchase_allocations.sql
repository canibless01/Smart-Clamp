-- Optional allocation of one NEW central-meter purchase, never transfer of an old allowance.
create table joint_purchase_plans (
 quote_id uuid primary key references quotes(id),
 payer_id uuid not null references profiles(id),
 building_id uuid not null references buildings(id),
 source_snapshot jsonb not null,
 content_hash text not null,
 created_at timestamptz not null default now()
);
create table joint_purchase_recipients (
 quote_id uuid not null references joint_purchase_plans(quote_id),
 wallet_id uuid not null references wallets(id),
 beneficiary_id uuid not null references profiles(id),
 room_id uuid not null references rooms(id),
 occupancy_id uuid references occupancies(id),
 room_label text not null,
 share_bps integer not null check(share_bps between 1 and 10000),
 primary key(quote_id,wallet_id)
);
create table joint_purchase_receipts (
 payment_id uuid not null references payments(id),
 wallet_id uuid not null references wallets(id),
 beneficiary_id uuid not null references profiles(id),
 room_label text not null,
 units_mwh bigint not null check(units_mwh>0),
 value_kobo bigint not null check(value_kobo>=0),
 source text not null,
 created_at timestamptz not null default now(),
 primary key(payment_id,wallet_id)
);
alter table energy_credit_lots drop constraint energy_credit_lots_payment_id_key;
alter table energy_credit_lots add constraint energy_credit_lot_payment_wallet unique(payment_id,wallet_id);
alter table joint_purchase_plans enable row level security;
alter table joint_purchase_recipients enable row level security;
alter table joint_purchase_receipts enable row level security;
revoke all on joint_purchase_plans,joint_purchase_recipients,joint_purchase_receipts from public,anon,authenticated;
create trigger joint_plan_immutable before update or delete on joint_purchase_plans for each row execute function private.immutable_record();
create trigger joint_recipient_immutable before update or delete on joint_purchase_recipients for each row execute function private.immutable_record();
create trigger joint_receipt_immutable before update or delete on joint_purchase_receipts for each row execute function private.immutable_record();
create index joint_receipts_user on joint_purchase_receipts(beneficiary_id,created_at desc);
