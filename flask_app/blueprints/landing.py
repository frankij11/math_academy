"""Public marketing pages: home, pricing, about."""

from flask import Blueprint, render_template, redirect, url_for

from flask_app.auth.session import current_user_id

landing_bp = Blueprint("landing", __name__)


@landing_bp.get("/")
def home():
    if current_user_id():
        return redirect(url_for("dashboard.home"))
    return render_template("landing/index.html")


@landing_bp.get("/pricing")
def pricing():
    return render_template("landing/pricing.html")
