# Ahmed Math Academy

Adaptive math practice app. Parent account → multiple students. Each student
gets a personalized learning path that prioritizes weak concepts.

**Stack:** Flask (thin web layer) + `ahmed_math` (pip-installable domain package)
+ Supabase (Postgres + Auth + Stripe Sync Engine) + Stripe.

> **v0.2 architecture note:** Stripe webhooks do NOT hit this app. Supabase's
> **Stripe Sync Engine** (one-click in the Supabase dashboard) receives Stripe
> webhooks directly and keeps `stripe.customers` / `stripe.subscriptions`
> in sync in your Postgres. Our app reads subscription state from a JOIN view.

---

## Architecture

```
project/
├─ ahmed_math/              ← pip-installable domain package
│  ├─ parent.py             ← Parent model (identity only — no subscription fields)
│  ├─ parent_view.py        ← Parent + derived tier (reads v_my_subscription)
│  ├─ student.py            ← Student profile
│  ├─ question.py / concept.py / attempt.py
│  ├─ tiers.py              ← Tier catalog + feature flags
│  ├─ practice/selector.py  ← Adaptive question selector
│  ├─ progress/             ← ConceptMastery + ProgressTracker
│  ├─ repositories/         ← ABCs + Supabase + in-memory impls
│  │  └─ (supabase_repos.SupabaseSubscriptionRepo reads v_my_subscription)
│  ├─ services/
│  │  ├─ supabase_auth.py   ← JWT verification, per-user clients
│  │  └─ stripe_billing.py  ← Checkout + Billing Portal ONLY (no webhooks)
│  └─ data/                 ← concepts.json + questions.json
│
├─ flask_app/               ← THIN Flask layer
│  ├─ blueprints/
│  │  └─ billing.py         ← /checkout, /success, /portal (NO /webhook)
│  └─ ...
│
└─ scripts/
   ├─ init_db.sql             ← Core schema + RLS
   ├─ init_stripe_view.sql    ← Run AFTER enabling Stripe Sync Engine
   ├─ seed_tier_prices.sql    ← Map Stripe price IDs to internal tier names
   ├─ seed_data.py            ← Load concepts + questions
   └─ create_admin.py
```

---

## Setup

### 1. Create Supabase project

1. Go to https://supabase.com/dashboard → **New project**.
2. **SQL Editor** → paste `scripts/init_db.sql` → Run.
3. **Settings → API** → copy to your `.env`:
   - Project URL → `SUPABASE_URL`
   - `anon` key → `SUPABASE_ANON_KEY`
   - `service_role` key → `SUPABASE_SERVICE_ROLE_KEY`
4. **Authentication → Providers → Email** — for dev, consider disabling
   "Confirm email" so you can sign in immediately.

### 2. Create Stripe products

1. Stay in Stripe **test mode** during dev.
2. **Products** → create 3 products, each with a monthly recurring price:
   - Daily Practice — $29/mo
   - Homework Helper — $79/mo
   - Elite with Ahmed — $500/mo
3. Copy each Price ID into your `.env`:
   - `STRIPE_PRICE_PRACTICE`, `STRIPE_PRICE_HOMEWORK`, `STRIPE_PRICE_ELITE`
4. **Developers → API keys** → copy secret → `STRIPE_SECRET_KEY`.

### 3. Enable Stripe Sync Engine in Supabase

**This is the step that replaces webhooks in your app.**

1. In Supabase Dashboard → **Integrations** → **Stripe**.
2. Click **Connect**. Paste your Stripe secret key.
3. Supabase registers a webhook with Stripe automatically and starts
   populating the `stripe` schema in your Postgres.
4. Wait for the initial backfill to finish (minutes).

### 4. Wire up the subscription view

1. Open `scripts/seed_tier_prices.sql`, replace the 3 placeholder price IDs
   with your real ones, and run it in the SQL Editor.
2. Run `scripts/init_stripe_view.sql` in the SQL Editor. This creates
   `public.v_my_subscription` — the JOIN of parents ↔ stripe.customers ↔
   stripe.subscriptions that the app reads.

### 5. Install + run

```bash
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# ...fill in Supabase URL + keys, Stripe key + price IDs...

python scripts/seed_data.py         # load concepts + questions

flask --app flask_app.wsgi run --debug
# -> http://localhost:5000
```

### 6. (Optional) Grant yourself Elite

```bash
python scripts/create_admin.py --email you@example.com --tier elite
```

> Note: with the Sync Engine architecture, this script creates the auth user
> and parent row, but the `tier` is derived from Stripe — to give yourself
> Elite for real, either create a free-trial subscription in Stripe, or add
> a feature-flag override in `ahmed_math/parent_view.py`.

---

## Data flow at a glance

### Checkout
```
User clicks Upgrade
  → POST /billing/checkout
  → StripeBillingService.create_checkout_session()
  → 303 redirect to checkout.stripe.com
  → user pays
  → redirect to /billing/success?session_id=cs_...
  → app fetches the session, saves stripe_customer_id on parent row
```

### Subscription state (continuous, outside our app)
```
Stripe
  → webhook to Supabase's Sync Engine (configured in dashboard)
  → stripe.customers / stripe.subscriptions rows updated
```

### Reading tier (every request from a logged-in parent)
```
Flask @login_required
  → session.get_parent_view()
  → SELECT * FROM public.v_my_subscription WHERE parent_id = auth.uid()
  → ParentView(tier='homework', status='active', ...)
```

---

## Adaptive engine (unchanged from v0.1)

Lives in `ahmed_math/progress/` and `ahmed_math/practice/selector.py`.
Simple weighted-sampling over concepts, biasing toward weak/unseen concepts
and soft-boosting questions that match the student's declared interests.
Swap out the selector class without touching the rest of the app.

---

## Security

- **Row-Level Security** on every user-owned table (`scripts/init_db.sql`).
- **Service-role key** server-only; never sent to the browser.
- **Supabase JWT** stored in httpOnly + SameSite=Lax + Secure session cookie.
- **Stripe keys** stored server-side only. Checkout redirects to Stripe's
  hosted page — no card data ever hits our servers.
- **Webhook signature verification** — not our problem. Supabase handles it.

Before going to production, still add: CSRF (Flask-WTF), rate limiting
(Flask-Limiter), security headers (Flask-Talisman), email verification
enforcement, and session rotation on login.

---

## Testing

```bash
pip install -e ".[dev]"
pytest
```

In-memory repos (`ahmed_math.repositories.InMemory*`) let you unit-test the
full domain without Supabase. `InMemorySubscriptionRepo.set(parent_id, tier=...)`
simulates the sync-engine view for tests.

---

## Deploy

Anything that runs `gunicorn flask_app.wsgi:app` works — Fly.io, Railway,
Cloud Run. Set all `.env.example` vars in production. No webhook endpoint
to configure anywhere (that's the whole point of this refactor).

When you switch to Stripe live mode:
1. Create live-mode products + prices.
2. Update `STRIPE_PRICE_*` env vars.
3. Re-run `seed_tier_prices.sql` with the live price IDs.
4. In Supabase → Integrations → Stripe, reconnect with your live Stripe key.
