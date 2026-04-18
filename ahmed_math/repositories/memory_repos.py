"""In-memory repositories — for tests and local dev without Supabase."""

from __future__ import annotations
import copy
from dataclasses import dataclass, field
from typing import Any, Optional

from ahmed_math.repositories.base import KVRepository, CompositeKeyRepository


class _InMemoryKVRepo(KVRepository):
    def __init__(self):
        self._store: dict[str, dict] = {}

    def get_by_id(self, key):
        row = self._store.get(key)
        return copy.deepcopy(row) if row else None

    def save(self, key, data):
        self._store[key] = copy.deepcopy(data)

    def delete(self, key):
        self._store.pop(key, None)

    def query_by_field(self, field, value, *, limit=None):
        hits = [copy.deepcopy(r) for r in self._store.values() if r.get(field) == value]
        return hits[:limit] if limit else hits

    def list_all(self, *, limit=1000):
        return [copy.deepcopy(r) for r in list(self._store.values())[:limit]]

    def query_in(self, field, values):
        vs = set(values)
        return [copy.deepcopy(r) for r in self._store.values() if r.get(field) in vs]

    def query_by_two_fields(self, f1, f2):
        return [
            copy.deepcopy(r) for r in self._store.values()
            if r.get(f1[0]) == f1[1] and r.get(f2[0]) == f2[1]
        ]

    def count(self) -> int:
        return len(self._store)


class InMemoryParentRepo(_InMemoryKVRepo): pass
class InMemoryStudentRepo(_InMemoryKVRepo): pass
class InMemoryQuestionRepo(_InMemoryKVRepo): pass
class InMemoryConceptRepo(_InMemoryKVRepo): pass
class InMemoryAttemptRepo(_InMemoryKVRepo): pass


class InMemoryMasteryRepo(CompositeKeyRepository):
    def __init__(self):
        self._store: dict[tuple[str, str], dict] = {}

    def get_by_keys(self, k1, k2):
        row = self._store.get((k1, k2))
        return copy.deepcopy(row) if row else None

    def save(self, k1, k2, data):
        self._store[(k1, k2)] = copy.deepcopy(data)

    def delete(self, k1, k2):
        self._store.pop((k1, k2), None)

    def query_by_field(self, field, value):
        return [copy.deepcopy(r) for r in self._store.values() if r.get(field) == value]


class InMemorySubscriptionRepo:
    """Mimics the v_my_subscription view in memory. Tests set rows directly:
        repos.subscriptions.set(parent_id, tier='practice', status='active')
    """
    def __init__(self):
        self._store: dict[str, dict] = {}

    def set(self, parent_id: str, *, tier: str = "free", status: str = "inactive",
            current_period_end: Optional[str] = None):
        self._store[parent_id] = {
            "parent_id": parent_id,
            "tier": tier,
            "status": status,
            "current_period_end": current_period_end,
        }

    def get_by_id(self, parent_id: str) -> Optional[dict]:
        return copy.deepcopy(self._store.get(parent_id))


@dataclass
class MemoryRepoBundle:
    parents: InMemoryParentRepo = field(default_factory=InMemoryParentRepo)
    students: InMemoryStudentRepo = field(default_factory=InMemoryStudentRepo)
    questions: InMemoryQuestionRepo = field(default_factory=InMemoryQuestionRepo)
    concepts: InMemoryConceptRepo = field(default_factory=InMemoryConceptRepo)
    attempts: InMemoryAttemptRepo = field(default_factory=InMemoryAttemptRepo)
    mastery: InMemoryMasteryRepo = field(default_factory=InMemoryMasteryRepo)
    subscriptions: InMemorySubscriptionRepo = field(default_factory=InMemorySubscriptionRepo)


def make_memory_repos() -> MemoryRepoBundle:
    return MemoryRepoBundle()
