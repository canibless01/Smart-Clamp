-- Retain original webhook digests and financial rows, not reusable card credentials/contact data.
with minimised as (
 update provider_events
 set payload=jsonb_build_object('schema_version',2,'event',kind,'data',jsonb_build_object('reference',reference),'payload_storage','minimal_historical_reference')
 where provider='paystack' and kind='charge.success' and payload->>'payload_storage' is distinct from 'minimal_verified_payment'
   and payload->>'payload_storage' is distinct from 'minimal_historical_reference'
 returning reference,body_hash
)
insert into audit_log(action,target_id,metadata)
select 'payment_event_data_minimised',p.id,jsonb_build_object('provider','paystack','reference',m.reference,'original_body_sha256',m.body_hash)
from minimised m left join payments p on p.provider_reference=m.reference;
