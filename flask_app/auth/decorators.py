"""Auth decorators: @login_required and @requires_feature."""

from __future__ import annotations
from functools import wraps
from flask import redirect, url_for, request, jsonify, flash

from flask_app.auth.session import current_user_id, get_parent_view, clear_session


def _wants_json() -> bool:
    return request.is_json or request.path.startswith("/api/")


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user_id():
            if _wants_json():
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("auth.login", next=request.path))

        pv = get_parent_view()
        if pv is None:
            clear_session()
            if _wants_json():
                return jsonify({"error": "Session expired"}), 401
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapper


def requires_feature(feature: str):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            pv = get_parent_view()
            if not pv.has_access_to(feature):
                if _wants_json():
                    return jsonify({
                        "error": "Upgrade required",
                        "feature": feature,
                        "current_tier": pv.tier.name,
                    }), 403
                flash("This feature requires a higher plan.", "info")
                return redirect(url_for("landing.pricing"))
            return view(*args, **kwargs)
        return wrapper
    return decorator
