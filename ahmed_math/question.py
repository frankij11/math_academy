"""Question = a multiple-choice math problem tied to one concept."""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class Choice(BaseModel):
    choice_id: str                              # "a" | "b" | "c" | "d"
    text: str


class Question(BaseModel):
    question_id: str
    concept_id: str                             # FK -> concepts.concept_id
    difficulty: int = Field(ge=1, le=5)
    foundational_tags: list[str] = Field(default_factory=list)
    interest_tags: list[str] = Field(default_factory=list)
    question_text: str
    choices: list[Choice]
    correct_answer: str                         # matches one of choices[].choice_id
    hint: str = ""
    explanation: str = ""

    # ---------- Loading ----------

    @classmethod
    def load_by_id(cls, repo, question_id: str) -> Optional["Question"]:
        data = repo.get_by_id(question_id)
        return cls.model_validate(data) if data else None

    @classmethod
    def list_by_concept(cls, repo, concept_id: str) -> list["Question"]:
        rows = repo.query_by_field("concept_id", concept_id)
        return [cls.model_validate(r) for r in rows]

    # ---------- Business logic ----------

    def is_correct(self, chosen_answer: str) -> bool:
        return chosen_answer == self.correct_answer

    def public_view(self) -> dict:
        """Version safe to send to student (no answer, no explanation yet)."""
        return {
            "question_id": self.question_id,
            "concept_id": self.concept_id,
            "difficulty": self.difficulty,
            "question_text": self.question_text,
            "choices": [c.model_dump() for c in self.choices],
            "hint": self.hint,
        }

    def review_view(self, chosen_answer: str) -> dict:
        """Version sent after answer submission — includes correct answer + explanation."""
        return {
            **self.public_view(),
            "correct_answer": self.correct_answer,
            "chosen_answer": chosen_answer,
            "is_correct": self.is_correct(chosen_answer),
            "explanation": self.explanation,
        }

    # ---------- Persistence ----------

    def save(self, repo) -> None:
        repo.save(self.question_id, self.model_dump(mode="json"))

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")
