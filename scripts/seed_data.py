"""Seed concepts.json + questions.json into Supabase.

Usage (after running scripts/init_db.sql):

    python scripts/seed_data.py

Idempotent — uses upsert so re-running updates existing rows.

Uses the service_role key (bypasses RLS) since only admins should seed.
Requires these env vars (see .env.example):
    SUPABASE_URL
    SUPABASE_SERVICE_ROLE_KEY
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client, Client

# Find project root regardless of where script is invoked from
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA_DIR = ROOT / "ahmed_math" / "data"

load_dotenv(ROOT / ".env")


def _client() -> Client:
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set.", file=sys.stderr)
        sys.exit(1)
    return create_client(url, key)


def seed_concepts(client: Client) -> int:
    path = DATA_DIR / "concepts.json"
    with path.open("r", encoding="utf-8") as f:
        rows = json.load(f)
    client.table("concepts").upsert(rows, on_conflict="concept_id").execute()
    return len(rows)


def seed_questions(client: Client) -> int:
    path = DATA_DIR / "questions.json"
    with path.open("r", encoding="utf-8") as f:
        rows = json.load(f)

    # Batch upserts to avoid hitting request size limits
    BATCH = 100
    total = 0
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i + BATCH]
        client.table("questions").upsert(chunk, on_conflict="question_id").execute()
        total += len(chunk)
        print(f"  ...upserted {total}/{len(rows)} questions")
    return total


def main():
    client = _client()
    print("Seeding concepts...")
    n_concepts = seed_concepts(client)
    print(f"  {n_concepts} concepts upserted.")

    print("Seeding questions...")
    n_questions = seed_questions(client)
    print(f"  {n_questions} questions upserted.")

    print("Done.")


if __name__ == "__main__":
    main()
