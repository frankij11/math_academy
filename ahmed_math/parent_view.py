"""ParentView — composition of a Parent and their current subscription state.

Architecture:
  - `public.parents` table holds identity (just email, name, stripe_customer_id).
  - Stripe Sync Engine populates `stripe.customers` and `stripe.subscriptions`
    directly from Stripe webhooks (no webhook hits our Flask app).
  - A public view `v_my_subscription` joins parents ↔ stripe.* and exposes
    each parent's active tier + status. RLS ensures you only see your own row.

This module loads a Parent plus the derived tier in one pass and presents a
unified `has_access_to()` / `effective_tier` interface to the rest of the app.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from ahmed_math.parent import Parent
from ahmed_math.tiers import Tier, TIERS, get_tier, FREE_TIER_QUESTION_LIMIT


ACTIVE_STATUSES = frozenset({"active", "trialing"})


@dataclass
class ParentView:
    """Parent + the resolved tier from their active Stripe subscription."""
    parent: Parent
    tier_name: str = "free"                     # raw value from the view
    status: str = "inactive"                    # 'active'|'trialing'|'past_due'|'inactive'
    current_period_end: Optional[datetime] = None
    free_attempts_used: int = 0                 # count of real attempts across all students

    # ---------- Derived properties ----------

    @property
    def tier(self) -> Tier:
        """The tier object the parent actually has access to right now."""
        if self.status in ACTIVE_STATUSES:
            return get_tier(self.tier_name)
        return TIERS["free"]

    @property
    def is_past_due(self) -> bool:
        return self.status == "past_due"

    @property
    def is_on_free_tier(self) -> bool:
        return self.tier.name == "free"

    @property
    def is_free_limit_reached(self) -> bool:
        """True if this parent is on free tier AND has used all their free attempts."""
        return self.is_on_free_tier and self.free_attempts_used >= FREE_TIER_QUESTION_LIMIT

    @property
    def free_attempts_remaining(self) -> int:
        if not self.is_on_free_tier:
            return -1   # unlimited
        return max(0, FREE_TIER_QUESTION_LIMIT - self.free_attempts_used)

    # ---------- Convenience passthroughs ----------

    def has_access_to(self, feature: str) -> bool:
        return self.tier.allows(feature)

    def can_add_student(self, current_count: int, max_students: int = 5) -> bool:
        if not self.has_access_to("multi_student"):
            return current_count < 1
        return current_count < max_students

    # Expose common parent fields directly (so templates can use pv.email etc.)
    @property
    def id(self) -> str: return self.parent.id
    @property
    def email(self) -> str: return self.parent.email
    @property
    def full_name(self) -> str: return self.parent.full_name
    @property
    def stripe_customer_id(self) -> Optional[str]: return self.parent.stripe_customer_id


def load_parent_view(
    *, parents_repo, sub_repo, parent_id: str,
    students_repo=None, attempts_repo=None,
) -> Optional[ParentView]:
    """Load a parent plus their active-subscription tier in one call.

    If `students_repo` and `attempts_repo` are provided, ALSO count the
    parent's total real attempts across all their students — used to
    enforce the free-tier 10-question limit. Optional so older callers
    (tests, CLI scripts) don't break.

    Returns None if no parent row exists. Returns a ParentView with free
    tier if there's no active subscription. View-not-exists (e.g. Stripe
    Sync Engine not yet enabled) degrades to free rather than 500ing.
    """
    parent = Parent.load_by_id(parents_repo, parent_id)
    if parent is None:
        return None

    sub_row = None
    try:
        sub_row = sub_repo.get_by_id(parent_id)
    except Exception:
        sub_row = None

    tier_name = (sub_row or {}).get("tier") or "free"
    status = (sub_row or {}).get("status") or "inactive"
    cpe = _parse_ts((sub_row or {}).get("current_period_end"))

    # Count free attempts only when we need it (on free tier and repos provided)
    attempts_used = 0
    active = status in ACTIVE_STATUSES
    effective_tier_is_free = (not active) or tier_name == "free"
    if effective_tier_is_free and students_repo is not None and attempts_repo is not None:
        attempts_used = _count_attempts_for_parent(
            students_repo=students_repo,
            attempts_repo=attempts_repo,
            parent_id=parent_id,
        )

    return ParentView(
        parent=parent,
        tier_name=tier_name,
        status=status,
        current_period_end=cpe,
        free_attempts_used=attempts_used,
    )


def _count_attempts_for_parent(*, students_repo, attempts_repo, parent_id: str) -> int:
    """Sum of attempts across all students belonging to this parent."""
    student_rows = students_repo.query_by_field("parent_id", parent_id)
    total = 0
    for s in student_rows:
        sid = s.get("id")
        if not sid:
            continue
        # We don't need the rows themselves — just the count. Limit high enough
        # that we count accurately up to well beyond the free limit.
        rows = attempts_repo.query_by_field("student_id", sid, limit=1000)
        total += len(rows)
    return total


def _parse_ts(v) -> Optional[datetime]:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None
