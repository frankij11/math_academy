"""Supabase (Postgres) repository implementations."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Optional

from supabase import Client

from ahmed_math.repositories.base import KVRepository, CompositeKeyRepository


class _SupabaseKVRepo(KVRepository):
    table: str = ""
    pk_col: str = "id"

    def __init__(self, client: Client):
        self.client = client

    def _t(self):
        return self.client.table(self.table)

    def get_by_id(self, key: str) -> Optional[dict]:
        res = self._t().select("*").eq(self.pk_col, key).limit(1).execute()
        rows = res.data or []
        return rows[0] if rows else None

    def save(self, key: str, data: dict) -> None:
        payload = {**data, self.pk_col: key}
        self._t().upsert(payload, on_conflict=self.pk_col).execute()

    def delete(self, key: str) -> None:
        self._t().delete().eq(self.pk_col, key).execute()

    def query_by_field(
        self, field: str, value: Any, *, limit: Optional[int] = None
    ) -> list[dict]:
        q = self._t().select("*").eq(field, value)
        if limit:
            q = q.limit(limit)
        return q.execute().data or []

    def list_all(self, *, limit: int = 1000) -> list[dict]:
        return self._t().select("*").limit(limit).execute().data or []

    def query_in(self, field: str, values: list[Any]) -> list[dict]:
        if not values:
            return []
        return self._t().select("*").in_(field, values).execute().data or []

    def query_by_two_fields(
        self, f1: tuple[str, Any], f2: tuple[str, Any]
    ) -> list[dict]:
        return (
            self._t().select("*")
            .eq(f1[0], f1[1]).eq(f2[0], f2[1])
            .execute().data or []
        )

    def count(self) -> int:
        # head=True -> no rows returned, just the count header.
        # RLS applies: this counts only rows the caller's JWT can see.
        res = self._t().select("*", count="exact", head=True).execute()
        return int(res.count or 0)


class SupabaseParentRepo(_SupabaseKVRepo):
    table = "parents"
    pk_col = "id"


class SupabaseStudentRepo(_SupabaseKVRepo):
    table = "students"
    pk_col = "id"


class SupabaseQuestionRepo(_SupabaseKVRepo):
    table = "questions"
    pk_col = "question_id"


class SupabaseConceptRepo(_SupabaseKVRepo):
    table = "concepts"
    pk_col = "concept_id"


class SupabaseAttemptRepo(_SupabaseKVRepo):
    table = "attempts"
    pk_col = "id"

    def query_by_field(self, field, value, *, limit=None):
        q = self._t().select("*").eq(field, value).order("answered_at", desc=True)
        if limit:
            q = q.limit(limit)
        return q.execute().data or []


class SupabaseMasteryRepo(CompositeKeyRepository):
    table = "concept_mastery"

    def __init__(self, client: Client):
        self.client = client

    def _t(self):
        return self.client.table(self.table)

    def get_by_keys(self, student_id, concept_id):
        res = (
            self._t().select("*")
            .eq("student_id", student_id).eq("concept_id", concept_id)
            .limit(1).execute()
        )
        rows = res.data or []
        return rows[0] if rows else None

    def save(self, student_id, concept_id, data):
        payload = {**data, "student_id": student_id, "concept_id": concept_id}
        self._t().upsert(
            payload, on_conflict="student_id,concept_id"
        ).execute()

    def delete(self, student_id, concept_id):
        (
            self._t().delete()
            .eq("student_id", student_id).eq("concept_id", concept_id)
            .execute()
        )

    def query_by_field(self, field, value):
        return self._t().select("*").eq(field, value).execute().data or []


class SupabaseSubscriptionRepo:
    """Read-only: queries the `public.v_my_subscription` view.

    The view JOINs parents ↔ stripe.customers ↔ stripe.subscriptions (synced by
    the Stripe Sync Engine) and returns one row per parent with their current
    tier + status. RLS on the view restricts each caller to their own row.
    """
    view = "v_my_subscription"

    def __init__(self, client: Client):
        self.client = client

    def get_by_id(self, parent_id: str) -> Optional[dict]:
        res = (
            self.client.table(self.view).select("*")
            .eq("parent_id", parent_id).limit(1).execute()
        )
        rows = res.data or []
        return rows[0] if rows else None


@dataclass
class RepoBundle:
    parents: SupabaseParentRepo
    students: SupabaseStudentRepo
    questions: SupabaseQuestionRepo
    concepts: SupabaseConceptRepo
    attempts: SupabaseAttemptRepo
    mastery: SupabaseMasteryRepo
    subscriptions: SupabaseSubscriptionRepo


def make_supabase_repos(client: Client) -> RepoBundle:
    return RepoBundle(
        parents=SupabaseParentRepo(client),
        students=SupabaseStudentRepo(client),
        questions=SupabaseQuestionRepo(client),
        concepts=SupabaseConceptRepo(client),
        attempts=SupabaseAttemptRepo(client),
        mastery=SupabaseMasteryRepo(client),
        subscriptions=SupabaseSubscriptionRepo(client),
    )
