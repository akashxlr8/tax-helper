"""
Flask application factory.
"""
from __future__ import annotations
import logging
from flask import Flask
from app.config import Config
from app.db import get_connection, initialize_schema

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = Config.SECRET_KEY

    # Initialize DB
    conn = get_connection(Config.DB_PATH)
    initialize_schema(conn)

    # Register blueprints
    from app.api.chat import chat_bp
    from app.api.profile_compute import profile_bp, compute_bp

    app.register_blueprint(chat_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(compute_bp)

    @app.route("/api/health")
    def health():
        return {"status": "ok", "provider": Config.LLM_PROVIDER, "model": Config.get_model()}

    return app
