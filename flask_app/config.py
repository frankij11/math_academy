"""Flask configuration — env-driven."""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")
    APP_NAME = "Ahmed Math Academy"
    ENV = os.environ.get("FLASK_ENV", "development")
    DEBUG = ENV == "development"
    TESTING = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = ENV != "development"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days

    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

    # Stripe: secret key + price IDs only. Webhooks go to Supabase directly,
    # so no STRIPE_WEBHOOK_SECRET is needed in this app.
    STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
    STRIPE_PRICE_PRACTICE = os.environ.get("STRIPE_PRICE_PRACTICE", "")
    STRIPE_PRICE_HOMEWORK = os.environ.get("STRIPE_PRICE_HOMEWORK", "")
    STRIPE_PRICE_ELITE = os.environ.get("STRIPE_PRICE_ELITE", "")

    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:5000")

    @classmethod
    def validate(cls) -> None:
        required = [
            "SUPABASE_URL",
            "SUPABASE_ANON_KEY",
            "SUPABASE_SERVICE_ROLE_KEY",
            "STRIPE_SECRET_KEY",
        ]
        for key in required:
            if not getattr(cls, key, ""):
                raise RuntimeError(
                    f"Config {key} is empty. Copy .env.example to .env and fill it in."
                )

    @classmethod
    def stripe_tier_prices(cls) -> dict[str, str]:
        return {
            "practice": cls.STRIPE_PRICE_PRACTICE,
            "homework": cls.STRIPE_PRICE_HOMEWORK,
            "elite": cls.STRIPE_PRICE_ELITE,
        }


class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    SECRET_KEY = "test-secret"
