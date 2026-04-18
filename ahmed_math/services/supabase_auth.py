"""Supabase Auth wrapper.

Two clients are needed:
  - `anon_client`: uses the anon/publishable key. Used for sign_up / sign_in
    flows where the user is authenticating for the first time.
  - `service_client`: uses the service_role key (server-only, NEVER expose).
    Used for JWT verification via auth.admin.get_user(jwt) and for bypassing
    RLS in backend jobs.

The Flask layer builds a *third* per-request client that inherits the user's
JWT so RLS applies — see flask_app/auth/session.py.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from supabase import create_client, Client


class AuthError(Exception):
    """Raised on any auth failure — sign-in, sign-up, token verification."""


@dataclass
class AuthResult:
    user_id: str
    email: str
    access_token: str
    refresh_token: str
    expires_at: Optional[int] = None


class SupabaseAuthService:
    """Domain-layer wrapper over supabase-py's auth client.

    Usage:
        svc = SupabaseAuthService(url, anon_key, service_key)
        result = svc.sign_up(email, password)
        result = svc.sign_in(email, password)
        user_info = svc.verify_jwt(token)  # -> {'id': ..., 'email': ...}
    """

    def __init__(self, url: str, anon_key: str, service_key: str):
        if not url or not anon_key or not service_key:
            raise ValueError(
                "Supabase URL, anon key, and service_role key are all required."
            )
        self.url = url
        self._anon: Client = create_client(url, anon_key)
        self._service: Client = create_client(url, service_key)

    # ---------- Sign up / in / out ----------

    def sign_up(self, email: str, password: str, *, full_name: str = "") -> AuthResult:
        try:
            res = self._anon.auth.sign_up({
                "email": email,
                "password": password,
                "options": {"data": {"full_name": full_name}},
            })
        except Exception as e:
            raise AuthError(f"Sign up failed: {e}") from e

        if res.user is None:
            raise AuthError("Sign up returned no user (email confirmation may be required).")

        # If email confirmation is ON, session will be None. Caller should handle.
        session = res.session
        return AuthResult(
            user_id=res.user.id,
            email=res.user.email or email,
            access_token=session.access_token if session else "",
            refresh_token=session.refresh_token if session else "",
            expires_at=session.expires_at if session else None,
        )

    def sign_in(self, email: str, password: str) -> AuthResult:
        try:
            res = self._anon.auth.sign_in_with_password({
                "email": email,
                "password": password,
            })
        except Exception as e:
            raise AuthError(f"Sign in failed: {e}") from e

        if not res.session or not res.user:
            raise AuthError("Invalid credentials.")

        return AuthResult(
            user_id=res.user.id,
            email=res.user.email or email,
            access_token=res.session.access_token,
            refresh_token=res.session.refresh_token,
            expires_at=res.session.expires_at,
        )

    def sign_out(self, access_token: str) -> None:
        # Best-effort — invalidate the JWT server-side.
        try:
            self._anon.auth.set_session(access_token, "")
            self._anon.auth.sign_out()
        except Exception:
            pass  # token may already be invalid — fine

    # ---------- Token verification (used by @login_required) ----------

    def verify_jwt(self, access_token: str) -> dict:
        """Validate an access token and return basic user info.

        Uses the admin API (service_role key) which calls Supabase's
        /auth/v1/user endpoint with the user's JWT. Returns a dict with at
        minimum 'id' and 'email'. Raises AuthError on any failure.
        """
        if not access_token:
            raise AuthError("Missing access token.")
        try:
            res = self._service.auth.get_user(access_token)
        except Exception as e:
            raise AuthError(f"Token verification failed: {e}") from e

        if not res or not res.user:
            raise AuthError("Token did not resolve to a user.")

        return {
            "id": res.user.id,
            "email": res.user.email,
            "full_name": (res.user.user_metadata or {}).get("full_name", ""),
        }

    def refresh(self, refresh_token: str) -> AuthResult:
        try:
            res = self._anon.auth.refresh_session(refresh_token)
        except Exception as e:
            raise AuthError(f"Refresh failed: {e}") from e

        if not res.session or not res.user:
            raise AuthError("Could not refresh session.")

        return AuthResult(
            user_id=res.user.id,
            email=res.user.email or "",
            access_token=res.session.access_token,
            refresh_token=res.session.refresh_token,
            expires_at=res.session.expires_at,
        )

    # ---------- Client factories (used by Flask auth layer) ----------

    def client_for_user(self, access_token: str) -> Client:
        """Build a Supabase client that will hit Postgres as the given user.

        Every request made with this client is subject to RLS policies for
        that user's uid. This is how we get row-level security "for free".
        """
        client: Client = create_client(self.url, self._anon.supabase_key)
        # supabase-py uses postgrest under the hood; setting the Authorization
        # header on postgrest + realtime makes subsequent queries run as user.
        client.postgrest.auth(access_token)
        return client

    def service_client(self) -> Client:
        """Service-role client (bypasses RLS). Use SPARINGLY on the server."""
        return self._service
