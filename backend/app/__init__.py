"""Flask application factory and extensions."""
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_socketio import SocketIO

from config import Config

db = SQLAlchemy()
jwt = JWTManager()
bcrypt = Bcrypt()
socketio = SocketIO(cors_allowed_origins="*")


def create_app(config_class=Config):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)

    # Return 401 for all JWT errors (so frontend gets consistent "unauthorized")
    @jwt.unauthorized_loader
    def unauthorized_callback(callback):
        return jsonify({"error": callback or "Missing or invalid authorization header"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(callback):
        return jsonify({"error": callback or "Invalid token"}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has expired"}), 401

    bcrypt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    socketio.init_app(app, async_mode="threading")

    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()
        # Add columns if missing (e.g. existing DBs)
        for sql in [
            "ALTER TABLE messages ADD COLUMN possible_categories TEXT",
            "ALTER TABLE users ADD COLUMN age INTEGER",
            "ALTER TABLE users ADD COLUMN gender VARCHAR(20)",
            "ALTER TABLE users ADD COLUMN avatar_url VARCHAR(512)",
        ]:
            try:
                db.session.execute(text(sql))
                db.session.commit()
            except Exception:
                db.session.rollback()

    from app.auth import auth_bp
    from app.conversations import conversations_bp
    from app.messages import messages_bp
    from app.users import users_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(conversations_bp, url_prefix="/api/conversations")
    app.register_blueprint(messages_bp, url_prefix="/api/conversations")

    # Register WebSocket handlers
    from app import sockets  # noqa: F401

    return app
