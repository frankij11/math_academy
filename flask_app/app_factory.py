"""Flask app factory."""

from flask import Flask

from flask_app.config import Config
from ahmed_math.services import SupabaseAuthService, StripeBillingService


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_class)

    if not app.config.get("TESTING"):
        config_class.validate()

    app.auth_service = SupabaseAuthService(
        url=app.config["SUPABASE_URL"],
        anon_key=app.config["SUPABASE_ANON_KEY"],
        service_key=app.config["SUPABASE_SERVICE_ROLE_KEY"],
    )
    app.stripe_service = StripeBillingService(
        api_key=app.config["STRIPE_SECRET_KEY"],
        tier_to_price_id=Config.stripe_tier_prices(),
    )

    from flask_app.blueprints.landing import landing_bp
    from flask_app.blueprints.auth_routes import auth_bp
    from flask_app.blueprints.dashboard import dashboard_bp
    from flask_app.blueprints.practice import practice_bp
    from flask_app.blueprints.students import students_bp
    from flask_app.blueprints.billing import billing_bp

    app.register_blueprint(landing_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(practice_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(billing_bp)

    from ahmed_math.tiers import TIERS

    @app.context_processor
    def inject_globals():
        return {"APP_NAME": app.config["APP_NAME"], "TIERS": TIERS}

    return app
