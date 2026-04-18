"""Repository pattern — ABCs + Supabase + in-memory implementations.

Supabase imports are lazy (PEP 562) so this package works for unit tests
without the supabase SDK installed.
"""

from ahmed_math.repositories.base import KVRepository, CompositeKeyRepository
from ahmed_math.repositories.memory_repos import (
    InMemoryParentRepo,
    InMemoryStudentRepo,
    InMemoryQuestionRepo,
    InMemoryConceptRepo,
    InMemoryAttemptRepo,
    InMemoryMasteryRepo,
    InMemorySubscriptionRepo,
    make_memory_repos,
)


_SUPABASE_EXPORTS = frozenset({
    "SupabaseParentRepo",
    "SupabaseStudentRepo",
    "SupabaseQuestionRepo",
    "SupabaseConceptRepo",
    "SupabaseAttemptRepo",
    "SupabaseMasteryRepo",
    "SupabaseSubscriptionRepo",
    "make_supabase_repos",
})


def __getattr__(name):
    if name in _SUPABASE_EXPORTS:
        from ahmed_math.repositories import supabase_repos as _sr
        return getattr(_sr, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "KVRepository", "CompositeKeyRepository",
    "SupabaseParentRepo", "SupabaseStudentRepo", "SupabaseQuestionRepo",
    "SupabaseConceptRepo", "SupabaseAttemptRepo", "SupabaseMasteryRepo",
    "SupabaseSubscriptionRepo", "make_supabase_repos",
    "InMemoryParentRepo", "InMemoryStudentRepo", "InMemoryQuestionRepo",
    "InMemoryConceptRepo", "InMemoryAttemptRepo", "InMemoryMasteryRepo",
    "InMemorySubscriptionRepo", "make_memory_repos",
]
