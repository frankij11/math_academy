"""Billing — Stripe Checkout + Billing Portal.

NO WEBHOOK ROUTE. Stripe webhooks go directly to Supabase's Stripe Sync
Engine (configured in the Supabase dashboard). This app only initiates
checkout and reads results.

Flow:
  1. User clicks Upgrade -> /billing/checkout -> Stripe Checkout page
  2. User pays -> Stripe redirects to /billing/success?session_id=cs_...
  3. We fetch the session from Stripe, pull the customer_id, and save it
     to the parent row. (Tier/status comes from the Sync Engine view.)
"""

from flask import (
    Blueprint, request, redirect, url_for, current_app, flash, render_template,
)

from ahmed_math.parent import Parent
from ahmed_math.tiers import TIERS
from flask_app.auth.decorators import login_required
from flask_app.auth.session import get_parent_view, get_user_repos

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")


@billing_bp.post("/checkout")
@login_required
def create_checkout():
    pv = get_parent_view()
    tier = (request.form.get("tier") or "").strip()
    if tier not in TIERS or tier == "free":
        flash("Pick a paid plan.", "error")
        return redirect(url_for("landing.pricing"))

    base = current_app.config["APP_BASE_URL"].rstrip("/")
    try:
        link = current_app.stripe_service.create_checkout_session(
            parent_id=pv.id,
            email=pv.email,
            tier=tier,
            success_url=f"{base}{url_for('billing.success')}?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{base}{url_for('landing.pricing')}",
            stripe_customer_id=pv.stripe_customer_id,
        )
    except Exception as e:
        current_app.logger.exception("Stripe checkout failed")
        flash(f"Could not start checkout: {e}", "error")
        return redirect(url_for("landing.pricing"))

    return redirect(link.checkout_url, code=303)


@billing_bp.get("/success")
@login_required
def success():
    """After Stripe redirects back, link the customer_id to the parent row
    if we don't have it yet. Subscription status itself is populated by the
    Sync Engine within a few seconds.
    """
    session_id = request.args.get("session_id")
    pv = get_parent_view()

    if session_id and not pv.stripe_customer_id:
        try:
            stripe_session = current_app.stripe_service.get_checkout_session(session_id)
            customer_id = getattr(stripe_session, "customer", None)
            if customer_id:
                repos = get_user_repos()
                parent = Parent.load_by_id(repos.parents, pv.id)
                if parent is not None:
                    parent.stripe_customer_id = customer_id
                    parent.save(repos.parents)
        except Exception as e:
            current_app.logger.warning("Could not link stripe customer: %s", e)

    return render_template("app/billing_success.html")


@billing_bp.post("/portal")
@login_required
def billing_portal():
    pv = get_parent_view()
    if not pv.stripe_customer_id:
        flash("No subscription yet.", "info")
        return redirect(url_for("landing.pricing"))

    base = current_app.config["APP_BASE_URL"].rstrip("/")
    url = current_app.stripe_service.create_billing_portal_session(
        customer_id=pv.stripe_customer_id,
        return_url=f"{base}{url_for('dashboard.home')}",
    )
    return redirect(url, code=303)
