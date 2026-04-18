"""Smoke test for v0.2: ParentView + subscription repo composition."""

from ahmed_math.parent import Parent
from ahmed_math.parent_view import load_parent_view
from ahmed_math.student import Student
from ahmed_math.question import Question, Choice
from ahmed_math.progress.tracker import ProgressTracker
from ahmed_math.repositories import make_memory_repos
from ahmed_math.tiers import FEATURE_DAILY_PRACTICE, FEATURE_AI_HOMEWORK


def _q(qid, cid, correct="a"):
    return Question(
        question_id=qid, concept_id=cid, difficulty=1,
        question_text="test?",
        choices=[Choice(choice_id="a", text="A"), Choice(choice_id="b", text="B")],
        correct_answer=correct,
    )


def test_parent_view_free_by_default():
    repos = make_memory_repos()
    Parent.create_new(repos.parents, "u1", "a@b.com")
    pv = load_parent_view(
        parents_repo=repos.parents, sub_repo=repos.subscriptions, parent_id="u1"
    )
    assert pv is not None
    assert pv.tier.name == "free"
    assert not pv.has_access_to(FEATURE_DAILY_PRACTICE)


def test_parent_view_reflects_active_subscription():
    repos = make_memory_repos()
    Parent.create_new(repos.parents, "u1", "a@b.com")
    # Simulate what the Supabase Sync Engine + v_my_subscription view provides:
    repos.subscriptions.set("u1", tier="homework", status="active")

    pv = load_parent_view(
        parents_repo=repos.parents, sub_repo=repos.subscriptions, parent_id="u1"
    )
    assert pv.tier.name == "homework"
    assert pv.has_access_to(FEATURE_DAILY_PRACTICE)
    assert pv.has_access_to(FEATURE_AI_HOMEWORK)


def test_past_due_downgrades_to_free():
    repos = make_memory_repos()
    Parent.create_new(repos.parents, "u1", "a@b.com")
    repos.subscriptions.set("u1", tier="elite", status="past_due")
    pv = load_parent_view(
        parents_repo=repos.parents, sub_repo=repos.subscriptions, parent_id="u1"
    )
    assert pv.tier.name == "free"
    assert pv.is_past_due


def test_attempt_updates_mastery():
    repos = make_memory_repos()
    q = _q("q1", "B3", correct="a")
    q.save(repos.questions)
    tracker = ProgressTracker(attempt_repo=repos.attempts, mastery_repo=repos.mastery)
    for chosen in ("a", "a", "b"):
        tracker.record_submission(student_id="stu1", question=q, chosen_answer=chosen)
    summary = tracker.student_summary("stu1")
    assert summary["total_attempts"] == 3
    assert summary["total_correct"] == 2


def test_student_belongs_to_parent():
    repos = make_memory_repos()
    s = Student.create_new(
        repos.students, parent_id="u1", display_name="Kid", grade_level=6,
    )
    assert s.belongs_to("u1")
    assert not s.belongs_to("u2")
