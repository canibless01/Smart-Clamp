-- Keep legacy API instances and future payload expansion from reintroducing raw provider credentials.
create function minimise_paystack_event_payload() returns trigger language plpgsql as $$
declare facts jsonb;
begin
 if NEW.provider='paystack' and NEW.kind='charge.success' then
  facts=jsonb_build_object('reference',NEW.reference);
  if jsonb_typeof(NEW.payload#>'{data,amount}')='number' and NEW.payload#>>'{data,amount}' ~ '^[0-9]+$' then
   facts=facts||jsonb_build_object('amount',NEW.payload#>'{data,amount}');
  end if;
  if NEW.payload#>>'{data,currency}'='NGN' then facts=facts||'{"currency":"NGN"}'::jsonb; end if;
  if NEW.payload#>>'{data,status}'='success' then facts=facts||'{"status":"success"}'::jsonb; end if;
  NEW.payload=jsonb_build_object('schema_version',2,'event',NEW.kind,'data',facts,'payload_storage',
   case when NEW.payload->>'payload_storage'='minimal_verified_payment' then 'minimal_verified_payment' else 'minimal_database_reference' end);
 end if;
 return NEW;
end $$;
revoke all on function minimise_paystack_event_payload() from public,anon,authenticated;
create trigger minimise_paystack_event_payload before insert or update of payload,provider,reference,kind on provider_events
for each row execute function minimise_paystack_event_payload();

-- The trigger now holds its table lock: also scrub rows committed by legacy
-- writers between the earlier cleanup and installation of this allowlist.
update provider_events set payload=payload where provider='paystack' and kind='charge.success';
