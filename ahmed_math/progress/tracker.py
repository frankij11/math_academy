"""ProgressTracker — orchestrates Attempt + ConceptMastery updates.

This is the entry point called after a student submits an answer. It:
  1. persists the immutable Attempt row
  2. updates the ConceptMastery aggregate
  3. returns a review dict for the UI
"""

from __future__ import annotations
from dataclasses import dataclass

from ahmed_math.attempt import Attempt
from ahmed_math.question import Question
from ahmed_math.progress.mastery import ConceptMastery


@dataclass
class SubmissionResult:
    """Everything the UI needs to show after a student answers."""
    attempt: Attempt
    question: Question
    mastery: ConceptMastery
    review: dict


class ProgressTracker:
    """Record attempts and roll them up into mastery.

    Injected repos make this testable with in-memory implementations.
    """

    def __init__(self, *, attempt_repo, mastery_repo):
        self.attempt_repo = attempt_repo
        self.mastery_repo = mastery_repo

    def record_submission(
        self,
        *,
        student_id: str,
        question: Question,
        chosen_answer: str,
        hint_used: bool = False,
    ) -> SubmissionResult:
        is_correct = question.is_correct(chosen_answer)

        attempt = Attempt(
            student_id=student_id,
            question_id=question.question_id,
            concept_id=question.concept_id,
            chosen_answer=chosen_answer,
            is_correct=is_correct,
            hint_used=hint_used,
        )
        attempt.save(self.attempt_repo)

        mastery = ConceptMastery.load(
            self.mastery_repo, student_id, question.concept_id
        )
        mastery.record_attempt(is_correct=is_correct, hint_used=hint_used)
        mastery.save(self.mastery_repo)

        return SubmissionResult(
            attempt=attempt,
            question=question,
            mastery=mastery,
            review=question.review_view(chosen_answer),
        )

    def student_summary(self, student_id: str) -> dict:
        """Headline stats for the student dashboard."""
        masteries = ConceptMastery.load_all_for_student(
            self.mastery_repo, student_id
        )
        total_attempts = sum(m.attempts_count for m in masteries)
        total_correct = sum(m.correct_count for m in masteries)
        accuracy = (total_correct / total_attempts) if total_attempts else 0.0

        return {
            "total_attempts": total_attempts,
            "total_correct": total_correct,
            "accuracy": accuracy,
            "concepts_started": len([m for m in masteries if m.attempts_count > 0]),
            "concepts_mastered": len([m for m in masteries if m.is_mastered]),
            "concepts_needing_work": len([m for m in masteries if m.is_weak]),
            "masteries": [m.to_dict() for m in masteries],
        }
