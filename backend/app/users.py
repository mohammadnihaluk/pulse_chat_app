"""Users API: list users (for creating conversations)."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_
from app import db
from app.models import User

users_bp = Blueprint("users", __name__)


@users_bp.route("", methods=["GET"])
@jwt_required()
def list_users():
    """List users (excluding current). Optional search by q=."""
    current_id = int(get_jwt_identity())
    q = (request.args.get("q") or "").strip().lower()
    query = User.query.filter(User.id != current_id)
    if q:
        query = query.filter(
            or_(User.username.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"))
        )
    users = query.limit(50).all()
    return jsonify({"users": [u.to_dict() for u in users]})
