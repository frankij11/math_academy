"""Students — parent creates and manages student profiles (1..N per parent)."""

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, abort,
)

from ahmed_math.student import Student, INTEREST_TAGS, AVATAR_COLORS
from flask_app.auth.decorators import login_required
from flask_app.auth.session import get_user_repos, get_parent_view

students_bp = Blueprint("students", __name__, url_prefix="/app/students")


@students_bp.get("/")
@login_required
def list_view():
    pv = get_parent_view()
    repos = get_user_repos()
    students = Student.list_for_parent(repos.students, pv.id)
    return render_template(
        "app/students.html",
        parent=pv,
        students=students,
        interest_tags=INTEREST_TAGS,
        avatar_colors=AVATAR_COLORS,
    )


@students_bp.get("/onboarding")
@login_required
def onboarding():
    """Shown right after signup, or whenever a parent has 0 students."""
    pv = get_parent_view()
    repos = get_user_repos()
    students = Student.list_for_parent(repos.students, pv.id)
    if students:
        return redirect(url_for("dashboard.home"))
    return render_template(
        "app/student_new.html",
        parent=pv,
        interest_tags=INTEREST_TAGS,
        avatar_colors=AVATAR_COLORS,
        is_onboarding=True,
    )


@students_bp.get("/new")
@login_required
def new_view():
    pv = get_parent_view()
    return render_template(
        "app/student_new.html",
        parent=pv,
        interest_tags=INTEREST_TAGS,
        avatar_colors=AVATAR_COLORS,
        is_onboarding=False,
    )


@students_bp.post("/")
@login_required
def create():
    pv = get_parent_view()
    repos = get_user_repos()

    existing = Student.list_for_parent(repos.students, pv.id)
    if not pv.can_add_student(len(existing)):
        flash("Upgrade your plan to add more students.", "info")
        return redirect(url_for("landing.pricing"))

    display_name = (request.form.get("display_name") or "").strip()
    grade_str = request.form.get("grade_level") or "6"
    avatar_color = request.form.get("avatar_color") or "teal"
    interests = request.form.getlist("interests")

    if not display_name:
        flash("Name is required.", "error")
        return redirect(url_for("students.new_view"))

    try:
        grade_level = max(1, min(12, int(grade_str)))
    except ValueError:
        grade_level = 6

    student = Student.create_new(
        repos.students,
        parent_id=pv.id,
        display_name=display_name,
        grade_level=grade_level,
        interests=interests,
        avatar_color=avatar_color if avatar_color in AVATAR_COLORS else "teal",
    )

    flash(f"{student.display_name} is ready to practice!", "success")
    return redirect(url_for("dashboard.home"))


@students_bp.post("/<student_id>/delete")
@login_required
def delete(student_id: str):
    pv = get_parent_view()
    repos = get_user_repos()
    student = Student.load_by_id(repos.students, student_id)
    if student is None or not student.belongs_to(pv.id):
        abort(404)
    student.delete(repos.students)
    flash("Student removed.", "info")
    return redirect(url_for("students.list_view"))
