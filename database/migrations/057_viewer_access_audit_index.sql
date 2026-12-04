-- Read-only access history is filtered by device and issuing resident, then paged by audit ID.
-- This adds no browser grants, mutable audit records or new application tables.
CREATE INDEX viewer_access_history_lookup
ON public.audit_log(target_id,(metadata->>'grant_owner_id'),id DESC)
WHERE action='viewer_device_read';
