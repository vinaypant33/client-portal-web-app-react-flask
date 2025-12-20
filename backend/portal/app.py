"""Application factory."""
import os

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from . import db
from .rules import ValidationError


class APIError(Exception):
    def __init__(self, status: int, message: str, **extra):
        super().__init__(message)
        self.status, self.message, self.extra = status, message, extra


def create_app(config: dict = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        DATABASE=os.environ.get("PORTAL_DB", os.path.join(app.instance_path, "portal.db")),
        SECRET_KEY=os.environ.get("PORTAL_SECRET", "dev-only-change-me"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)
    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)
    app.teardown_appcontext(db.close_db)

    with app.app_context():
        db.get_db().executescript(db.SCHEMA.read_text())

    @app.errorhandler(APIError)
    def api_error(e):
        return jsonify(error=e.message, **e.extra), e.status

    @app.errorhandler(ValidationError)
    def validation_error(e):
        return jsonify(error="Please correct the highlighted fields.", fields=e.errors), 422

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify(error=e.description), e.code

    from . import admin, auth, notifications, reports, tickets

    for blueprint in (auth.bp, tickets.bp, notifications.bp, admin.bp, reports.bp):
        app.register_blueprint(blueprint, url_prefix="/api")

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app
