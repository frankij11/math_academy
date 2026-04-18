-- Seed tier_prices — maps each Stripe price ID to our internal tier name.
--
-- How to use:
--   1. In Stripe Dashboard, create 3 products with recurring monthly prices:
--        - "Daily Practice" @ $29/mo
--        - "Homework Helper" @ $79/mo
--        - "Elite with Ahmed" @ $500/mo
--   2. Copy each product's Price ID (starts with `price_`).
--   3. Replace the placeholder values below with your real price IDs.
--   4. Run this script in the Supabase SQL Editor.
--
-- You MUST run this before `v_my_subscription` can resolve tiers.

insert into public.tier_prices (tier, stripe_price_id) values
    ('practice', 'price_REPLACE_WITH_PRACTICE_PRICE_ID'),
    ('homework', 'price_REPLACE_WITH_HOMEWORK_PRICE_ID'),
    ('elite',    'price_REPLACE_WITH_ELITE_PRICE_ID')
on conflict (tier) do update
    set stripe_price_id = excluded.stripe_price_id;
