"""Attempt = one student's answer to one question. Immutable log entry."""

from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Attempt(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    student_id: str
    question_id: str
    concept_id: str
    chosen_answer: str
    is_correct: bool
    hint_used: bool = False
    answered_at: datetime = Field(default_factory=datetime.utcnow)

    # ---------- Loading ----------

    @classmethod
    def load_for_student(
        cls, repo, student_id: str, *, limit: int = 100
    ) -> list["Attempt"]:
        rows = repo.query_by_field("student_id", student_id, limit=limit)
        return [cls.model_validate(r) for r in rows]

    @classmethod
    def load_for_student_concept(
        cls, repo, student_id: str, concept_id: str
    ) -> list["Attempt"]:
        rows = repo.query_by_two_fields(
            ("student_id", student_id), ("concept_id", concept_id)
        )
        return [cls.model_validate(r) for r in rows]

    # ---------- Persistence ----------

    def save(self, repo) -> None:
        repo.save(self.id, self.model_dump(mode="json"))

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")
