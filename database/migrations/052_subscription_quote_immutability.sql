-- Reviewed price/provider identity/expiry cannot be silently rewritten before checkout.
create trigger subscription_quote_immutable before update or delete on subscription_quotes
for each row execute function private.immutable_record();
