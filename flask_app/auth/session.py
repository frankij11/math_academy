"""Session helpers — store Supabase JWT in a Flask cookie, build per-request
RLS-scoped Supabase clients, load Parent + active subscription together.
"""

from __future__ import annotations
from typing import Optional
from flask import session, g, current_app

from ahmed_math.parent_view import ParentView, load_parent_view
from ahmed_math.repositories import make_supabase_repos
from ahmed_math.repositories.supabase_repos import RepoBundle


SESSION_USER_ID = "user_id"
SESSION_ACCESS_TOKEN = "access_token"
SESSION_REFRESH_TOKEN = "refresh_token"
SESSION_EMAIL = "email"


def set_session(*, user_id, email, access_token, refresh_token):
    session.permanent = True
    session[SESSION_USER_ID] = user_id
    session[SESSION_EMAIL] = email
    session[SESSION_ACCESS_TOKEN] = access_token
    session[SESSION_REFRESH_TOKEN] = refresh_token


def clear_session():
    for k in (SESSION_USER_ID, SESSION_ACCESS_TOKEN, SESSION_REFRESH_TOKEN, SESSION_EMAIL):
        session.pop(k, None)


def current_user_id() -> Optional[str]:
    return session.get(SESSION_USER_ID)


def current_access_token() -> Optional[str]:
    return session.get(SESSION_ACCESS_TOKEN)


def get_user_repos() -> RepoBundle:
    if "repos" in g:
        return g.repos
    token = current_access_token()
    if token:
        client = current_app.auth_service.client_for_user(token)
    else:
        client = current_app.auth_service.service_client()
    g.repos = make_supabase_repos(client)
    return g.repos


def get_service_repos() -> RepoBundle:
    client = current_app.auth_service.service_client()
    return make_supabase_repos(client)


def get_parent_view() -> Optional[ParentView]:
    """Currently-signed-in parent + their resolved tier. Cached on g."""
    uid = current_user_id()
    if not uid:
        return None
    if "parent_view" in g:
        return g.parent_view
    repos = get_user_repos()
    g.parent_view = load_parent_view(
        parents_repo=repos.parents,
        sub_repo=repos.subscriptions,
        parent_id=uid,
        students_repo=repos.students,
        attempts_repo=repos.attempts,
    )
    return g.parent_view
