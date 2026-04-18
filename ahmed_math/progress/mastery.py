"""Per-(student, concept) mastery aggregate.

This is the table the adaptive question selector reads from — so hot-path
selection doesn't need to scan the full attempts log.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# Mastery thresholds — the adaptive engine's tuning knobs.
# Keep simple & functional; swap out algorithm later without touching callers.
MASTERY_THRESHOLD = 0.80        # >= this = mastered, deprioritize
WEAK_THRESHOLD = 0.60           # < this = weak, prioritize
MIN_ATTEMPTS_FOR_MASTERY = 3    # need at least this many attempts to call it mastered


class ConceptMastery(BaseModel):
    student_id: str
    concept_id: str
    attempts_count: int = 0
    correct_count: int = 0
    hint_used_count: int = 0
    last_attempted_at: Optional[datetime] = None

    # ---------- Derived ----------

    @property
    def mastery_score(self) -> float:
        """Fraction correct. 0.0 if no attempts yet."""
        if self.attempts_count == 0:
            return 0.0
        return self.correct_count / self.attempts_count

    @property
    def is_mastered(self) -> bool:
        return (
            self.attempts_count >= MIN_ATTEMPTS_FOR_MASTERY
            and self.mastery_score >= MASTERY_THRESHOLD
        )

    @property
    def is_weak(self) -> bool:
        return (
            self.attempts_count >= MIN_ATTEMPTS_FOR_MASTERY
            and self.mastery_score < WEAK_THRESHOLD
        )

    @property
    def status_label(self) -> str:
        """Human-readable bucket for UI."""
        if self.attempts_count == 0:
            return "not_started"
        if self.attempts_count < MIN_ATTEMPTS_FOR_MASTERY:
            return "in_progress"
        if self.is_mastered:
            return "mastered"
        if self.is_weak:
            return "needs_work"
        return "developing"

    # ---------- Loading ----------

    @classmethod
    def load(
        cls, repo, student_id: str, concept_id: str
    ) -> "ConceptMastery":
        """Always returns an instance — zeros if none exists yet."""
        data = repo.get_by_keys(student_id, concept_id)
        if data:
            return cls.model_validate(data)
        return cls(student_id=student_id, concept_id=concept_id)

    @classmethod
    def load_all_for_student(cls, repo, student_id: str) -> list["ConceptMastery"]:
        rows = repo.query_by_field("student_id", student_id)
        return [cls.model_validate(r) for r in rows]

    # ---------- Business logic ----------

    def record_attempt(self, *, is_correct: bool, hint_used: bool) -> None:
        """Update mastery from a new attempt. Caller must save()."""
        self.attempts_count += 1
        if is_correct:
            self.correct_count += 1
        if hint_used:
            self.hint_used_count += 1
        self.last_attempted_at = datetime.utcnow()

    # ---------- Persistence ----------

    def save(self, repo) -> None:
        repo.save(
            self.student_id, self.concept_id, self.model_dump(mode="json")
        )

    def to_dict(self) -> dict:
        d = self.model_dump(mode="json")
        d["mastery_score"] = self.mastery_score
        d["status_label"] = self.status_label
        return d
