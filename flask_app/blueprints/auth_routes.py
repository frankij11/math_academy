"""Auth routes: signup, login, logout."""

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, current_app,
)

from ahmed_math.parent import Parent
from ahmed_math.services.supabase_auth import AuthError
from flask_app.auth.session import (
    set_session, clear_session, current_user_id, get_service_repos,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.get("/signup")
def signup_view():
    if current_user_id():
        return redirect(url_for("dashboard.home"))
    return render_template("auth/signup.html")


@auth_bp.post("/signup")
def signup_submit():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    full_name = (request.form.get("full_name") or "").strip()

    if not email or not password:
        flash("Email and password are required.", "error")
        return redirect(url_for("auth.signup_view"))
    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("auth.signup_view"))

    try:
        result = current_app.auth_service.sign_up(
            email=email, password=password, full_name=full_name
        )
    except AuthError as e:
        flash(str(e), "error")
        return redirect(url_for("auth.signup_view"))

    # Create the Parent row using the service client (RLS won't block it;
    # we're creating the user's own row and trust the Supabase user_id).
    repos = get_service_repos()
    Parent.create_new(
        repos.parents,
        parent_id=result.user_id,
        email=result.email,
        full_name=full_name,
    )

    # If email confirmation is on, there's no session yet — send to login.
    if not result.access_token:
        flash("Check your email to confirm your account.", "info")
        return redirect(url_for("auth.login"))

    set_session(
        user_id=result.user_id,
        email=result.email,
        access_token=result.access_token,
        refresh_token=result.refresh_token,
    )
    return redirect(url_for("students.onboarding"))


@auth_bp.get("/login")
def login():
    if current_user_id():
        return redirect(url_for("dashboard.home"))
    return render_template("auth/login.html", next=request.args.get("next", ""))


@auth_bp.post("/login")
def login_submit():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    next_url = request.form.get("next") or url_for("dashboard.home")

    try:
        result = current_app.auth_service.sign_in(email=email, password=password)
    except AuthError as e:
        flash(str(e), "error")
        return redirect(url_for("auth.login"))

    set_session(
        user_id=result.user_id,
        email=result.email,
        access_token=result.access_token,
        refresh_token=result.refresh_token,
    )

    # If this is their first login and no Parent row exists yet, create one.
    repos = get_service_repos()
    if Parent.load_by_id(repos.parents, result.user_id) is None:
        Parent.create_new(
            repos.parents,
            parent_id=result.user_id,
            email=result.email,
        )

    return redirect(next_url)


@auth_bp.post("/logout")
@auth_bp.get("/logout")
def logout():
    from flask import session
    token = session.get("access_token")
    if token:
        current_app.auth_service.sign_out(token)
    clear_session()
    return redirect(url_for("landing.home"))
