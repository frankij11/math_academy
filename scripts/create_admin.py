"""Create or upgrade a parent to a given tier — useful for seeding test users
and for granting yourself / Ahmed a complimentary Elite account.

Usage:
    python scripts/create_admin.py --email you@example.com --tier elite

If the auth user already exists, this just flips their subscription tier.
If not, it creates a new confirmed auth user with a random password and
prints a magic-link-style note (you'll want them to use password reset
to set their real password).
"""

import argparse
import os
import secrets
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument(
        "--tier",
        choices=["free", "practice", "homework", "elite"],
        default="elite",
    )
    parser.add_argument("--full-name", default="")
    args = parser.parse_args()

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        print("Need SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY in env.", file=sys.stderr)
        sys.exit(1)

    client = create_client(url, key)

    # Find or create the auth user
    user_id = None
    try:
        existing = client.auth.admin.list_users()
        # list_users returns a paginated result; iterate users
        users = getattr(existing, "users", None) or existing
        for u in users:
            if getattr(u, "email", None) == args.email:
                user_id = u.id
                break
    except Exception:
        pass

    if not user_id:
        temp_password = secrets.token_urlsafe(16)
        created = client.auth.admin.create_user({
            "email": args.email,
            "password": temp_password,
            "email_confirm": True,
            "user_metadata": {"full_name": args.full_name},
        })
        user_id = created.user.id if hasattr(created, "user") else created["user"]["id"]
        print(f"Created auth user {args.email}")
        print(f"Temp password (tell them to use 'forgot password'): {temp_password}")

    # Upsert the parent row with the target tier
    payload = {
        "id": user_id,
        "email": args.email,
        "full_name": args.full_name,
        "subscription_tier": args.tier,
        "subscription_status": "active" if args.tier != "free" else "inactive",
    }
    client.table("parents").upsert(payload, on_conflict="id").execute()
    print(f"Parent {args.email} set to tier={args.tier} (active).")


if __name__ == "__main__":
    main()
