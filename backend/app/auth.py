from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from app import db, bcrypt
from app.models import User
from app.validators import (
    validate_email,
    validate_password,
    validate_username,
    validate_age,
    validate_gender,
    validate_avatar_url,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new user. Validates email, password, username."""
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") if data.get("password") is not None else ""

    ok, err = validate_username(username)
    if not ok:
        return jsonify({"error": err}), 400
    ok, err = validate_email(email)
    if not ok:
        return jsonify({"error": err}), 400
    ok, err = validate_password(password)
    if not ok:
        return jsonify({"error": err}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already taken"}), 409
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    age_val = None
    if "age" in data:
        ok, err = validate_age(data["age"])
        if not ok:
            return jsonify({"error": err}), 400
        v = data["age"]
        try:
            age_val = int(v) if v is not None and str(v).strip() != "" else None
        except (TypeError, ValueError):
            age_val = None

    gender_val = None
    if "gender" in data:
        ok, err = validate_gender(data["gender"])
        if not ok:
            return jsonify({"error": err}), 400
        v = data["gender"]
        gender_val = (str(v).strip().lower() or None) if v is not None else None

    user = User(
        username=username,
        email=email,
        password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
        age=age_val,
        gender=gender_val,
    )
    db.session.add(user)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        "message": "User registered successfully",
        "user": user.to_dict(),
        "access_token": access_token,
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """Login with email and password; return JWT. Validates format and length."""
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") if data.get("password") is not None else ""

    ok, err = validate_email(email)
    if not ok:
        return jsonify({"error": err}), 400
    if not password:
        return jsonify({"error": "Password is required"}), 400
    if len(password) > 128:
        return jsonify({"error": "Invalid credentials"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid email or password"}), 401

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        "message": "Login successful",
        "user": user.to_dict(),
        "access_token": access_token,
    })


@auth_bp.route("/verify", methods=["GET"])
@jwt_required()
def verify():
    return jsonify({"valid": True})


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    """Return current user (requires valid JWT)."""
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict())


@auth_bp.route("/profile", methods=["PATCH"])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json() or {}
    # Username and email are not updatable via this endpoint.
    if "age" in data:
        ok, err = validate_age(data["age"])
        if not ok:
            return jsonify({"error": err}), 400
        v = data["age"]
        try:
            user.age = int(v) if v is not None and str(v).strip() != "" else None
        except (TypeError, ValueError):
            user.age = None
    if "gender" in data:
        ok, err = validate_gender(data["gender"])
        if not ok:
            return jsonify({"error": err}), 400
        v = data["gender"]
        user.gender = (str(v).strip().lower() or None) if v is not None else None
    if "avatar_url" in data:
        ok, err = validate_avatar_url(data["avatar_url"])
        if not ok:
            return jsonify({"error": err}), 400
        v = data["avatar_url"]
        user.avatar_url = (str(v).strip() or None) if v is not None else None

    db.session.commit()
    return jsonify(user.to_dict())


@auth_bp.route("/logout", methods=["POST"])
@jwt_required(optional=True)
def logout():
    return jsonify({"message": "Logged out"}), 200
