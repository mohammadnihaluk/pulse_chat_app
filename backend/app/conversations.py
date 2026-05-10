"""Conversations API: list, create direct/group, get one, leave group."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Conversation, ConversationParticipant, User, ConversationReadState

conversations_bp = Blueprint("conversations", __name__)


def _user_in_conversation(user_id, conversation):
    """Check if user is a participant."""
    return any(p.user_id == user_id for p in conversation.participants)


@conversations_bp.route("", methods=["GET"])
@jwt_required()
def list_conversations():
    """List all conversations for the current user."""
    user_id = int(get_jwt_identity())
    participations = ConversationParticipant.query.filter_by(user_id=user_id).all()
    convos = [p.conversation for p in participations]
    return jsonify({
        "conversations": [c.to_dict(include_messages=False) for c in convos],
    })


@conversations_bp.route("", methods=["POST"])
@jwt_required()
def create_conversation():
    """Create a direct (1-to-1) or group conversation."""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    conv_type = data.get("type", "direct")
    participant_ids = data.get("participant_ids", [])
    name = data.get("name", "").strip()

    if conv_type not in ("direct", "group"):
        return jsonify({"error": "type must be 'direct' or 'group'"}), 400

    if conv_type == "direct":
        if len(participant_ids) != 1:
            return jsonify({"error": "Direct chat requires exactly one other participant_id"}), 400
        other_id = participant_ids[0]
        if other_id == user_id:
            return jsonify({"error": "Cannot create direct chat with yourself"}), 400
        other = User.query.get(other_id)
        if not other:
            return jsonify({"error": "Other user not found"}), 404
        # Check if direct conversation already exists between these two users
        my_conv_ids = [p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=user_id).all()]
        for conv_id in my_conv_ids:
            conv = Conversation.query.get(conv_id)
            if conv and conv.type == "direct" and len(conv.participants) == 2:
                if any(p.user_id == other_id for p in conv.participants):
                    return jsonify(conv.to_dict()), 200
        conv = Conversation(type="direct", name=None)
        db.session.add(conv)
        db.session.flush()
        db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=user_id))
        db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=other_id))
    else:
        if not participant_ids:
            return jsonify({"error": "Group chat requires at least one participant_id"}), 400
        image_url = (data.get("image_url") or "").strip() or None
        conv = Conversation(type="group", name=name or "Group Chat", image_url=image_url)
        db.session.add(conv)
        db.session.flush()
        db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=user_id))
        for uid in participant_ids:
            if uid != user_id and User.query.get(uid):
                db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=uid))

    db.session.commit()
    return jsonify(conv.to_dict()), 201


@conversations_bp.route("/<int:conversation_id>", methods=["GET"])
@jwt_required()
def get_conversation(conversation_id):
    """Get a single conversation by id (must be participant)."""
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    return jsonify(conv.to_dict(include_messages=False))


@conversations_bp.route("/<int:conversation_id>", methods=["DELETE"])
@jwt_required()
def delete_conversation(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    db.session.delete(conv)
    db.session.commit()
    return "", 204


@conversations_bp.route("/<int:conversation_id>/leave", methods=["POST"])
@jwt_required()
def leave_conversation(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if conv.type != "group":
        return jsonify({"error": "Can only leave group conversations"}), 400
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    part = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    if part:
        db.session.delete(part)
    read_state = ConversationReadState.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    if read_state:
        db.session.delete(read_state)
    db.session.commit()
    return "", 204
