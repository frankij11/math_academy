-- Ahmed Math Academy — Stripe subscription view
--
-- PREREQUISITE: enable the Stripe Sync Engine in the Supabase Dashboard
-- (Integrations -> Stripe -> Connect). That creates the `stripe` schema with
-- tables `stripe.customers`, `stripe.subscriptions`, `stripe.products`, etc.
--
-- Then populate `public.tier_prices` (see scripts/seed_tier_prices.sql) so
-- this view can map Stripe price IDs to our internal tier names.
--
-- Run this script in the SQL Editor after those two prerequisites are met.

-- ============================================================================
-- v_my_subscription — each caller sees only their own row (RLS via parents)
-- ============================================================================
--
-- We use security_invoker = on so the view runs with the caller's privileges.
-- That means the existing `parents read own` RLS policy applies and each user
-- only ever sees their own subscription row.

create or replace view public.v_my_subscription
with (security_invoker = on) as
with active_sub as (
    -- Pick the newest active-ish subscription per customer.
    -- NOTE: Stripe Sync Engine stores subscription items in a jsonb `items`
    -- column matching the Stripe API shape. If your sync engine version
    -- differs, adjust the `price_id` extraction below.
    select
        s.customer,
        s.status,
        s.current_period_end,
        (s.items -> 'data' -> 0 -> 'price' ->> 'id') as price_id,
        row_number() over (
            partition by s.customer
            order by s.created desc
        ) as rn
    from stripe.subscriptions s
    where s.status in ('active', 'trialing', 'past_due')
)
select
    p.id                                         as parent_id,
    coalesce(tp.tier, 'free')                    as tier,
    coalesce(a.status, 'inactive')               as status,
    to_timestamp((a.current_period_end)::bigint) as current_period_end
from public.parents p
left join active_sub a
    on a.customer = p.stripe_customer_id
    and a.rn = 1
left join public.tier_prices tp
    on tp.stripe_price_id = a.price_id;

-- Grant PostgREST access — Supabase auto-exposes public views via REST.
grant select on public.v_my_subscription to authenticated;
