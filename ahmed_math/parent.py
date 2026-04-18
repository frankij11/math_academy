"""Parent = account owner.

Subscription state is NOT stored here. Supabase's Stripe Sync Engine keeps
`stripe.customers` and `stripe.subscriptions` in sync with Stripe directly.
We only keep `stripe_customer_id` as the link key. Tier / status lookups are
done via ParentView (ahmed_math/parent_view.py) which joins a public SQL view.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class Parent(BaseModel):
    id: str                                      # uuid from auth.users
    email: EmailStr
    full_name: str = ""

    # Link to Stripe — set once after first checkout; everything else lives in
    # `stripe.customers` / `stripe.subscriptions` (synced by Supabase).
    stripe_customer_id: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @classmethod
    def load_by_id(cls, repo, parent_id: str) -> Optional["Parent"]:
        data = repo.get_by_id(parent_id)
        return cls.model_validate(data) if data else None

    @classmethod
    def load_by_email(cls, repo, email: str) -> Optional["Parent"]:
        rows = repo.query_by_field("email", email)
        return cls.model_validate(rows[0]) if rows else None

    @classmethod
    def create_new(cls, repo, parent_id: str, email: str, full_name: str = "") -> "Parent":
        parent = cls(id=parent_id, email=email, full_name=full_name)
        parent.save(repo)
        return parent

    def save(self, repo) -> None:
        self.updated_at = datetime.utcnow()
        repo.save(self.id, self.model_dump(mode="json"))

    def delete(self, repo) -> None:
        repo.delete(self.id)

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")
