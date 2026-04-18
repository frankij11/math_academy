"""Concept = a foundational math skill in the prerequisite graph (A1 → C4 for MVP)."""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class Concept(BaseModel):
    concept_id: str                             # e.g., "A1", "B3"
    course: str                                 # "Pre-Arithmetic", "Algebra I", ...
    skill: str                                  # short name, e.g., "Solving 1-Step Linear Equations"
    grade_level: int = Field(ge=1, le=12)
    concept_level: int                          # ordering along the learning path
    prerequisite_ids: list[str] = Field(default_factory=list)
    description: str = ""

    # ---------- Loading ----------

    @classmethod
    def load_by_id(cls, repo, concept_id: str) -> Optional["Concept"]:
        data = repo.get_by_id(concept_id)
        return cls.model_validate(data) if data else None

    @classmethod
    def load_all(cls, repo) -> list["Concept"]:
        return [cls.model_validate(r) for r in repo.list_all()]

    @classmethod
    def load_many(cls, repo, concept_ids: list[str]) -> list["Concept"]:
        if not concept_ids:
            return []
        return [cls.model_validate(r) for r in repo.query_in("concept_id", concept_ids)]

    # ---------- Business logic ----------

    def prerequisites(self, repo) -> list["Concept"]:
        return Concept.load_many(repo, self.prerequisite_ids)

    # ---------- Persistence ----------

    def save(self, repo) -> None:
        repo.save(self.concept_id, self.model_dump(mode="json"))

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")
