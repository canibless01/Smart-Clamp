-- Explicit per-device opt-in. A saved schedule never implies worker delivery.
create table device_report_schedules (
 device_id uuid primary key references devices(id),
 recipient_id uuid not null references profiles(id),
 enabled boolean not null default false,
 version integer not null check(version>0),
 scope jsonb not null,
 enabled_since timestamptz not null,
 period_start timestamptz not null,
 next_check_at timestamptz not null,
 last_report_id uuid references reports(id),
 last_completed_at timestamptz,
 last_error text,
 updated_at timestamptz not null default now()
);
create index device_report_schedule_due on device_report_schedules(next_check_at) where enabled;
alter table device_report_schedules enable row level security;
revoke all on device_report_schedules from public,anon,authenticated;
create table scheduled_report_issues (
 device_id uuid not null references devices(id),
 recipient_id uuid not null references profiles(id),
 period_start timestamptz not null,
 period_end timestamptz not null check(period_end>period_start),
 report_id uuid unique not null references reports(id),
 created_at timestamptz not null default now(),
 primary key(device_id,recipient_id,period_start)
);
alter table scheduled_report_issues enable row level security;
revoke all on scheduled_report_issues from public,anon,authenticated;

-- An intervening residence/ownership change pauses opt-in, even if scope later returns.
create function pause_device_report_schedule() returns trigger language plpgsql as $$
declare previous_room uuid;
begin
 if TG_TABLE_NAME='devices' then
  with paused as (
   update device_report_schedules set enabled=false,version=version+1,last_error='scope_changed',updated_at=now()
   where device_id=NEW.id and enabled returning device_id
  ) insert into audit_log(action,target_id,metadata)
    select 'report_schedule_paused',device_id,'{"reason":"scope_changed"}'::jsonb from paused;
 else
  if TG_OP='UPDATE' then previous_room=OLD.room_id; end if;
  with paused as (
   update device_report_schedules set enabled=false,version=version+1,last_error='scope_changed',updated_at=now()
   where enabled and device_id in(select id from devices where room_id=NEW.room_id or room_id=previous_room) returning device_id
  ) insert into audit_log(action,target_id,metadata)
    select 'report_schedule_paused',device_id,'{"reason":"scope_changed"}'::jsonb from paused;
 end if;
 return NEW;
end $$;
revoke all on function pause_device_report_schedule() from public,anon,authenticated;
create trigger pause_report_on_device_scope after update of owner_id,room_id,building_id on devices
for each row when (OLD.owner_id is distinct from NEW.owner_id or OLD.room_id is distinct from NEW.room_id or OLD.building_id is distinct from NEW.building_id)
execute function pause_device_report_schedule();
create trigger pause_report_on_residence after insert or update of tenant_id,room_id,end_at on occupancies
for each row execute function pause_device_report_schedule();
