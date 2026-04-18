"""WSGI entry point.

    $ gunicorn flask_app.wsgi:app
    # or for local dev:
    $ flask --app flask_app.wsgi run --debug
"""

from flask_app.app_factory import create_app

app = create_app()


if __name__ == "__main__":
    # Dev convenience: `python -m flask_app.wsgi`
    app.run(host="0.0.0.0", port=5000, debug=app.config.get("DEBUG", False))
