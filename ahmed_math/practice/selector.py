"""Adaptive question selector.

Simple, readable, swappable. The "algorithm" here is intentionally basic so
it's easy to understand and replace with IRT / spaced-repetition / ML later
without touching callers.

Selection strategy (MVP):
  1. Build a candidate concept pool for the student:
       - "needs_work" concepts come first (low mastery_score, enough attempts)
       - "in_progress" concepts (some attempts, not yet 3)
       - "not_started" concepts (from the student's grade-level and below)
  2. Weight-sample one concept from the pool.
  3. Within that concept, pick a question the student has NOT attempted yet.
     If all have been attempted, allow repeats (oldest-seen first).
  4. Optionally filter by the student's interest_tags for engagement.
"""

from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Optional

from ahmed_math.question import Question
from ahmed_math.concept import Concept
from ahmed_math.progress.mastery import ConceptMastery


class NoQuestionsAvailable(Exception):
    """Raised when no questions can be served — e.g. empty question bank."""


# Selection weights — higher = picked more often
WEIGHT_NEEDS_WORK = 5
WEIGHT_IN_PROGRESS = 3
WEIGHT_NOT_STARTED = 2
WEIGHT_MASTERED = 1           # still review occasionally


@dataclass
class SelectionContext:
    """Everything QuestionSelector needs about the student."""
    student_id: str
    grade_level: int
    interest_tags: list[str]


class QuestionSelector:
    def __init__(
        self,
        *,
        question_repo,
        concept_repo,
        attempt_repo,
        mastery_repo,
        rng: Optional[random.Random] = None,
    ):
        self.question_repo = question_repo
        self.concept_repo = concept_repo
        self.attempt_repo = attempt_repo
        self.mastery_repo = mastery_repo
        self.rng = rng or random.Random()

    # ---------- Public entry point ----------

    def next_question(self, ctx: SelectionContext) -> Question:
        """Return the next question for this student. Raises if none available."""
        concept_id = self._pick_concept(ctx)
        return self._pick_question_for_concept(concept_id, ctx)

    # ---------- Concept selection ----------

    def _pick_concept(self, ctx: SelectionContext) -> str:
        """Weighted pick across concepts available to this student."""
        all_concepts = Concept.load_all(self.concept_repo)
        # Clamp to student's grade level and below (no Algebra II for a 6th grader)
        eligible = [c for c in all_concepts if c.grade_level <= ctx.grade_level]
        if not eligible:
            # Fallback: student grade below our bank — use lowest-level concepts
            eligible = sorted(all_concepts, key=lambda c: c.concept_level)[:3]
        if not eligible:
            raise NoQuestionsAvailable("No concepts loaded in database.")

        masteries = {
            m.concept_id: m
            for m in ConceptMastery.load_all_for_student(
                self.mastery_repo, ctx.student_id
            )
        }

        weighted: list[tuple[str, int]] = []
        for c in eligible:
            m = masteries.get(c.concept_id)
            w = self._weight_for(m)
            weighted.append((c.concept_id, w))

        ids, weights = zip(*weighted)
        return self.rng.choices(ids, weights=weights, k=1)[0]

    @staticmethod
    def _weight_for(mastery: Optional[ConceptMastery]) -> int:
        if mastery is None or mastery.attempts_count == 0:
            return WEIGHT_NOT_STARTED
        if mastery.is_weak:
            return WEIGHT_NEEDS_WORK
        if mastery.is_mastered:
            return WEIGHT_MASTERED
        return WEIGHT_IN_PROGRESS

    # ---------- Question selection within a concept ----------

    def _pick_question_for_concept(
        self, concept_id: str, ctx: SelectionContext
    ) -> Question:
        pool = Question.list_by_concept(self.question_repo, concept_id)
        if not pool:
            raise NoQuestionsAvailable(f"No questions for concept {concept_id!r}.")

        # Filter out questions the student has already attempted
        attempted_ids = {
            a["question_id"]
            for a in self.attempt_repo.query_by_field(
                "student_id", ctx.student_id, limit=500
            )
            if a.get("concept_id") == concept_id
        }
        unseen = [q for q in pool if q.question_id not in attempted_ids]
        candidates = unseen if unseen else pool   # allow repeats if exhausted

        # Boost questions matching student interests (soft preference, not hard filter)
        if ctx.interest_tags:
            interesting = [
                q for q in candidates
                if any(t in ctx.interest_tags for t in q.interest_tags)
            ]
            if interesting and self.rng.random() < 0.7:
                candidates = interesting

        return self.rng.choice(candidates)
