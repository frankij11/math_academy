"""Subscription tiers — single source of truth for feature gating.

Free is a TRIAL, not a permanent free tier. The `FREE_TRIAL_QUESTION_LIMIT`
is enforced in the practice blueprint; after that many tracked attempts the
user is hard-walled into upgrading.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, Optional

TierName = Literal["free", "practice", "homework", "elite"]


# How many real practice attempts a free-tier parent gets across ALL their
# students combined before they hit the paywall. The 3 sample questions on
# the landing page don't count — they're client-side only.
FREE_TIER_QUESTION_LIMIT = 10


# Hard cap on the free trial. Enforced on every /next and /submit call.
FREE_TRIAL_QUESTION_LIMIT = 10


@dataclass(frozen=True)
class Tier:
    name: TierName
    display_name: str
    price_cents: int
    rank: int
    features: frozenset[str]
    tagline: str
    question_quota: Optional[int] = None      # None = unlimited

    def allows(self, feature: str) -> bool:
        return feature in self.features

    def at_least(self, other: "Tier") -> bool:
        return self.rank >= other.rank

    @property
    def price_display(self) -> str:
        if self.price_cents == 0:
            return "Free trial"
        return f"${self.price_cents // 100}/mo"

    @property
    def is_trial(self) -> bool:
        return self.name == "free"


# Feature flags
FEATURE_DAILY_PRACTICE = "daily_practice"
FEATURE_PROGRESS_TRACKING = "progress_tracking"
FEATURE_MULTI_STUDENT = "multi_student"
FEATURE_DIAGNOSTIC = "diagnostic"
FEATURE_AI_HOMEWORK = "ai_homework"
FEATURE_TUTOR_SESSIONS = "tutor_sessions"
FEATURE_OFFICE_HOURS = "office_hours"


TIERS: dict[TierName, Tier] = {
    "free": Tier(
        name="free",
        display_name="Free Trial",
        price_cents=0,
        rank=0,
        features=frozenset({
            FEATURE_DAILY_PRACTICE,
            FEATURE_PROGRESS_TRACKING,
        }),
        tagline=f"{FREE_TRIAL_QUESTION_LIMIT} questions on the house. Then choose a plan.",
        question_quota=FREE_TRIAL_QUESTION_LIMIT,
    ),
    "practice": Tier(
        name="practice",
        display_name="Daily Practice",
        price_cents=2900,
        rank=1,
        features=frozenset({
            FEATURE_DAILY_PRACTICE,
            FEATURE_PROGRESS_TRACKING,
            FEATURE_MULTI_STUDENT,
            FEATURE_DIAGNOSTIC,
        }),
        tagline="Unlimited daily practice that adapts to your kid.",
    ),
    "homework": Tier(
        name="homework",
        display_name="Homework Helper",
        price_cents=7900,
        rank=2,
        features=frozenset({
            FEATURE_DAILY_PRACTICE,
            FEATURE_PROGRESS_TRACKING,
            FEATURE_MULTI_STUDENT,
            FEATURE_DIAGNOSTIC,
            FEATURE_AI_HOMEWORK,
        }),
        tagline="Practice + AI that guides, never gives the answer.",
    ),
    "elite": Tier(
        name="elite",
        display_name="Elite with Ahmed",
        price_cents=50000,
        rank=3,
        features=frozenset({
            FEATURE_DAILY_PRACTICE,
            FEATURE_PROGRESS_TRACKING,
            FEATURE_MULTI_STUDENT,
            FEATURE_DIAGNOSTIC,
            FEATURE_AI_HOMEWORK,
            FEATURE_TUTOR_SESSIONS,
            FEATURE_OFFICE_HOURS,
        }),
        tagline="Weekly 1:1 sessions + office hours with Ahmed.",
    ),
}


def get_tier(name: str | None) -> Tier:
    if not name:
        return TIERS["free"]
    return TIERS.get(name, TIERS["free"])
