"""Practice — fetch next question, submit answer, view review.

Free tier:
  Parents on the free tier are hard-capped at FREE_TIER_QUESTION_LIMIT (10)
  real attempts across all their students. The gate runs on BOTH /next and
  /submit — can't slip through by reloading the page or hand-crafting a POST.

  When tripped, returns HTTP 402 (Payment Required) with an `upgrade_url`.
  The frontend (question.js) checks for 402 and swaps the question card for
  a paywall prompt.
"""

from flask import Blueprint, render_template, request, jsonify, abort, url_for

from ahmed_math.student import Student
from ahmed_math.question import Question
from ahmed_math.practice.selector import (
    QuestionSelector, SelectionContext, NoQuestionsAvailable,
)
from ahmed_math.progress.tracker import ProgressTracker
from ahmed_math.tiers import FREE_TIER_QUESTION_LIMIT
from flask_app.auth.decorators import login_required
from flask_app.auth.session import get_user_repos, get_parent_view

practice_bp = Blueprint("practice", __name__, url_prefix="/app/practice")


# ---------- Helpers ----------

def _load_student_for_parent(student_id: str) -> Student:
    pv = get_parent_view()
    repos = get_user_repos()
    student = Student.load_by_id(repos.students, student_id)
    if student is None or not student.belongs_to(pv.id):
        abort(404)
    return student


def _paywall_response():
    """HTTP 402 with structured payload the frontend can turn into a paywall."""
    return jsonify({
        "error": "free_limit_reached",
        "message": (
            f"You've used your {FREE_TIER_QUESTION_LIMIT} free practice questions. "
            f"Upgrade to keep building the pyramid."
        ),
        "limit": FREE_TIER_QUESTION_LIMIT,
        "upgrade_url": url_for("landing.pricing"),
    }), 402


def _quota_payload(pv):
    """Return {used, limit, remaining} — or None for paid tiers."""
    if not pv.is_on_free_tier:
        return None
    return {
        "used": pv.free_attempts_used,
        "limit": FREE_TIER_QUESTION_LIMIT,
        "remaining": pv.free_attempts_remaining,
    }


# ---------- Pages ----------

@practice_bp.get("/<student_id>")
@login_required
def session_view(student_id: str):
    student = _load_student_for_parent(student_id)
    pv = get_parent_view()
    return render_template(
        "app/practice.html",
        student=student,
        pv=pv,
        free_limit=FREE_TIER_QUESTION_LIMIT,
    )


@practice_bp.get("/<student_id>/progress")
@login_required
def progress_view(student_id: str):
    student = _load_student_for_parent(student_id)
    repos = get_user_repos()
    tracker = ProgressTracker(
        attempt_repo=repos.attempts, mastery_repo=repos.mastery
    )
    summary = tracker.student_summary(student.id)

    from ahmed_math.concept import Concept
    concepts = {c.concept_id: c for c in Concept.load_all(repos.concepts)}
    for m in summary["masteries"]:
        c = concepts.get(m["concept_id"])
        if c:
            m["skill"] = c.skill
            m["course"] = c.course

    return render_template(
        "app/progress.html", student=student, summary=summary
    )


# ---------- JSON API ----------

@practice_bp.get("/<student_id>/next")
@login_required
def api_next_question(student_id: str):
    student = _load_student_for_parent(student_id)
    pv = get_parent_view()

    # Guard BEFORE running the selector — cheap to short-circuit
    if pv.is_free_limit_reached:
        return _paywall_response()

    repos = get_user_repos()
    selector = QuestionSelector(
        question_repo=repos.questions,
        concept_repo=repos.concepts,
        attempt_repo=repos.attempts,
        mastery_repo=repos.mastery,
    )
    ctx = SelectionContext(
        student_id=student.id,
        grade_level=student.grade_level,
        interest_tags=student.interests,
    )
    try:
        question = selector.next_question(ctx)
    except NoQuestionsAvailable as e:
        return jsonify({"error": str(e)}), 503

    payload = question.public_view()
    q = _quota_payload(pv)
    if q:
        payload["quota"] = q
    return jsonify(payload)


@practice_bp.post("/<student_id>/submit")
@login_required
def api_submit_answer(student_id: str):
    student = _load_student_for_parent(student_id)
    data = request.get_json(silent=True) or {}

    question_id = (data.get("question_id") or "").strip()
    chosen = (data.get("chosen_answer") or "").strip()
    hint_used = bool(data.get("hint_used", False))
    if not question_id or not chosen:
        return jsonify({"error": "question_id and chosen_answer are required"}), 400

    pv = get_parent_view()

    # Guard again on submit so a determined user can't bypass by hand-crafting
    # the POST if the cap is already reached.
    if pv.is_free_limit_reached:
        return _paywall_response()

    repos = get_user_repos()
    question = Question.load_by_id(repos.questions, question_id)
    if question is None:
        return jsonify({"error": "Unknown question"}), 404

    tracker = ProgressTracker(
        attempt_repo=repos.attempts, mastery_repo=repos.mastery
    )
    result = tracker.record_submission(
        student_id=student.id,
        question=question,
        chosen_answer=chosen,
        hint_used=hint_used,
    )

    response = {
        "review": result.review,
        "mastery": result.mastery.to_dict(),
    }

    # Recompute quota (the attempt we just wrote should be reflected).
    # ParentView is cached on `g` and doesn't auto-refresh, so compute inline.
    if pv.is_on_free_tier:
        new_used = pv.free_attempts_used + 1
        response["quota"] = {
            "used": new_used,
            "limit": FREE_TIER_QUESTION_LIMIT,
            "remaining": max(0, FREE_TIER_QUESTION_LIMIT - new_used),
            "limit_reached": new_used >= FREE_TIER_QUESTION_LIMIT,
        }
    return jsonify(response)
