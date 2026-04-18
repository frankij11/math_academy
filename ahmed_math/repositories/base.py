"""Abstract repository contracts.

Two flavors:
  - KVRepository: single primary key (parents, students, questions, concepts, attempts)
  - CompositeKeyRepository: two-part key (concept_mastery keyed by student_id + concept_id)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Optional


class KVRepository(ABC):
    """Single-primary-key repository."""

    @abstractmethod
    def get_by_id(self, key: str) -> Optional[dict]:
        ...

    @abstractmethod
    def save(self, key: str, data: dict) -> None:
        ...

    @abstractmethod
    def delete(self, key: str) -> None:
        ...

    @abstractmethod
    def query_by_field(
        self, field: str, value: Any, *, limit: Optional[int] = None
    ) -> list[dict]:
        ...

    @abstractmethod
    def list_all(self, *, limit: int = 1000) -> list[dict]:
        ...

    # Optional but commonly used — default is to raise so callers fail loud
    # if the backend doesn't support it.
    def query_in(self, field: str, values: list[Any]) -> list[dict]:
        raise NotImplementedError

    def query_by_two_fields(
        self, f1: tuple[str, Any], f2: tuple[str, Any]
    ) -> list[dict]:
        raise NotImplementedError

    def count(self) -> int:
        """Total rows visible to the caller. Used for quota checks.

        The Supabase impl uses Postgres `count=exact` via PostgREST and runs
        under the user's JWT, so RLS limits the count to their own rows.
        """
        raise NotImplementedError


class CompositeKeyRepository(ABC):
    """Two-part-key repository (used for concept_mastery)."""

    @abstractmethod
    def get_by_keys(self, k1: str, k2: str) -> Optional[dict]:
        ...

    @abstractmethod
    def save(self, k1: str, k2: str, data: dict) -> None:
        ...

    @abstractmethod
    def delete(self, k1: str, k2: str) -> None:
        ...

    @abstractmethod
    def query_by_field(self, field: str, value: Any) -> list[dict]:
        ...
