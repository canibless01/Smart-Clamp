-- Bounded restart-safe historical recovery for missed recurring-payment webhooks.
alter table platform_accounts add column scan_until timestamptz;
alter table platform_accounts add column scan_page integer not null default 1 check(scan_page>=1);
