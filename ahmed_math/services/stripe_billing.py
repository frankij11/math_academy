"""Stripe integration — checkout + billing portal only.

Webhook handling is OUT OF THIS APP. Supabase's Stripe Sync Engine
(enabled in the Supabase dashboard) receives webhooks directly and keeps
the `stripe.customers` / `stripe.subscriptions` tables in sync. Our app
just reads those tables via the `v_my_subscription` view.

Uses stripe-python >=15.0 with the StripeClient pattern.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from stripe import StripeClient


@dataclass
class CheckoutLink:
    session_id: str
    checkout_url: str


class StripeBillingService:
    def __init__(self, *, api_key: str, tier_to_price_id: dict[str, str]):
        """
        Args:
            api_key: Stripe secret key (sk_test_... or sk_live_...).
            tier_to_price_id: {"practice": "price_...", "homework": "price_...",
                               "elite": "price_..."}
        """
        self.client = StripeClient(api_key)
        self.tier_to_price = dict(tier_to_price_id)

    def create_checkout_session(
        self,
        *,
        parent_id: str,
        email: str,
        tier: str,
        success_url: str,
        cancel_url: str,
        stripe_customer_id: Optional[str] = None,
    ) -> CheckoutLink:
        price_id = self.tier_to_price.get(tier)
        if not price_id:
            raise ValueError(f"No Stripe price configured for tier {tier!r}.")

        params: dict = {
            "mode": "subscription",
            "line_items": [{"price": price_id, "quantity": 1}],
            "success_url": success_url,
            "cancel_url": cancel_url,
            # client_reference_id ties the Stripe customer back to our parent
            # row so we can pick it up after checkout (see StripeBillingService
            # docstring in README for the post-checkout flow).
            "client_reference_id": parent_id,
            "metadata": {"parent_id": parent_id, "tier": tier},
            "subscription_data": {
                "metadata": {"parent_id": parent_id, "tier": tier},
            },
            "allow_promotion_codes": True,
        }
        if stripe_customer_id:
            params["customer"] = stripe_customer_id
        else:
            params["customer_email"] = email

        session = self.client.checkout.sessions.create(params=params)
        return CheckoutLink(session_id=session.id, checkout_url=session.url)

    def create_billing_portal_session(
        self, *, customer_id: str, return_url: str
    ) -> str:
        session = self.client.billing_portal.sessions.create(
            params={"customer": customer_id, "return_url": return_url}
        )
        return session.url

    def get_checkout_session(self, session_id: str):
        """Fetch a completed checkout session — used on the success page to
        pick up the customer_id Stripe just created and link it to the parent.
        """
        return self.client.checkout.sessions.retrieve(session_id)
