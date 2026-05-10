"""Messages API and real-time delivery."""
import json
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import selectinload
from app import db
from app.models import Conversation, ConversationParticipant, Message, MessageReaction, User, ConversationReadState
from app.ai.services import process_message_ai, get_smart_replies
from app import socketio

messages_bp = Blueprint("messages", __name__)

# Allowed emoji for reactions (single chars or short names)
ALLOWED_EMOJI = frozenset({"👍", "❤️", "😂", "🎉", "🔥", "👏", "😮", "😢"})


def _user_in_conversation(user_id, conversation):
    return any(p.user_id == user_id for p in conversation.participants)


@messages_bp.route("/<int:conversation_id>/messages", methods=["GET"])
@jwt_required()
def list_messages(conversation_id):
    """List messages in a conversation (optional limit/before for pagination)."""
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    limit = min(int(request.args.get("limit", 50)), 100)
    messages = (
        Message.query.options(selectinload(Message.reactions))
        .filter_by(conversation_id=conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
        .all()
    )
    messages = list(reversed(messages))
    read_state = ConversationReadState.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    my_last_read_message_id = read_state.last_read_message_id if read_state else None
    other_read_states = {}
    for p in conv.participants:
        if p.user_id != user_id:
            rs = ConversationReadState.query.filter_by(conversation_id=conversation_id, user_id=p.user_id).first()
            if rs and rs.last_read_message_id is not None:
                other_read_states[p.user_id] = rs.last_read_message_id
    return jsonify({
        "messages": [m.to_dict() for m in messages],
        "my_last_read_message_id": my_last_read_message_id,
        "read_by": other_read_states,
    })


@messages_bp.route("/<int:conversation_id>/messages", methods=["POST"])
@jwt_required()
def send_message(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    data = request.get_json() or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Message content is required"}), 400

    ai_result = process_message_ai(content)
    possible_cats = ai_result.get("possible_categories") or []
    msg = Message(
        conversation_id=conversation_id,
        sender_id=user_id,
        content=content,
        category=ai_result["category"],
        possible_categories=json.dumps(possible_cats[:2]) if possible_cats else None,
        is_toxic=ai_result["is_toxic"],
        toxicity_score=ai_result["toxicity_score"],
    )
    db.session.add(msg)
    db.session.commit()
    msg_dict = msg.to_dict()

    room = f"conversation_{conversation_id}"
    socketio.emit("new_message", msg_dict, room=room)

    return jsonify(msg_dict), 201


@messages_bp.route("/<int:conversation_id>/messages/smart-replies", methods=["POST"])
@jwt_required()
def smart_replies(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    data = request.get_json() or {}
    text = data.get("text")
    context = [m.content for m in conv.messages[-8:] if m.content]
    if not text and context:
        text = context[-1] if context else ""
    suggestions = get_smart_replies(text, context)
    return jsonify({"suggestions": suggestions})


@messages_bp.route("/<int:conversation_id>/assistant", methods=["POST"])
@jwt_required()
def chat_assistant(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "message is required"}), 400

    reply = f"[Assistant] You said: {user_message}. (LLM integration placeholder.)"
    return jsonify({"reply": reply})


@messages_bp.route("/<int:conversation_id>/summarize", methods=["POST"])
@jwt_required()
def summarize_conversation(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.options(
        selectinload(Conversation.messages).selectinload(Message.sender)
    ).get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    from app.ai.hf_client import summarize_chat
    messages_text = "\n".join(m.content or "" for m in conv.messages if m.content)
    message_list = [
        {
            "content": m.content,
            "category": m.category,
            "sender_name": m.sender.username if m.sender else None,
        }
        for m in conv.messages
    ]
    summary = summarize_chat(messages_text, message_list=message_list)
    return jsonify({"summary": summary})


@messages_bp.route("/<int:conversation_id>/read", methods=["POST"])
@jwt_required()
def mark_read(conversation_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    data = request.get_json() or {}
    last_read_message_id = data.get("last_read_message_id")
    if last_read_message_id is not None:
        msg = Message.query.filter_by(id=last_read_message_id, conversation_id=conversation_id).first()
        if not msg:
            return jsonify({"error": "Message not found"}), 400
    state = ConversationReadState.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    if not state:
        state = ConversationReadState(conversation_id=conversation_id, user_id=user_id)
        db.session.add(state)
    state.last_read_message_id = last_read_message_id
    db.session.commit()
    user = User.query.get(user_id)
    room = f"conversation_{conversation_id}"
    socketio.emit("read_receipt", {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "username": user.username if user else None,
        "last_read_message_id": last_read_message_id,
    }, room=room)
    return jsonify({"last_read_message_id": last_read_message_id})


@messages_bp.route("/<int:conversation_id>/messages/<int:message_id>/reactions", methods=["POST"])
@jwt_required()
def add_reaction(conversation_id, message_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    msg = Message.query.filter_by(id=message_id, conversation_id=conversation_id).first()
    if not msg:
        return jsonify({"error": "Message not found"}), 404
    data = request.get_json() or {}
    emoji = (data.get("emoji") or "👍").strip() or "👍"
    if emoji not in ALLOWED_EMOJI:
        emoji = "👍"
    existing = MessageReaction.query.filter_by(message_id=message_id, user_id=user_id, emoji=emoji).first()
    if existing:
        return jsonify({"reaction": existing.emoji, "message_id": message_id}), 200
    reaction = MessageReaction(message_id=message_id, user_id=user_id, emoji=emoji)
    db.session.add(reaction)
    db.session.commit()
    room = f"conversation_{conversation_id}"
    msg_dict = msg.to_dict()
    socketio.emit("reaction_added", {"message_id": message_id, "conversation_id": conversation_id, "message": msg_dict}, room=room)
    return jsonify({"reaction": emoji, "message_id": message_id}), 201


@messages_bp.route("/<int:conversation_id>/messages/<int:message_id>/reactions", methods=["DELETE"])
@jwt_required()
def remove_reaction(conversation_id, message_id):
    """Remove a reaction. Query: ?emoji=👍 (default 👍). Emits reaction_removed."""
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403
    emoji = (request.args.get("emoji") or "👍").strip() or "👍"
    if emoji not in ALLOWED_EMOJI:
        emoji = "👍"
    reaction = MessageReaction.query.filter_by(message_id=message_id, user_id=user_id, emoji=emoji).first()
    if reaction:
        db.session.delete(reaction)
        db.session.commit()
        msg = Message.query.get(message_id)
        room = f"conversation_{conversation_id}"
        msg_dict = msg.to_dict() if msg else {"id": message_id, "reactions": []}
        socketio.emit("reaction_removed", {"message_id": message_id, "conversation_id": conversation_id, "message": msg_dict}, room=room)
    return jsonify({"message_id": message_id}), 200


@messages_bp.route("/<int:conversation_id>/messages/<int:message_id>", methods=["DELETE"])
@jwt_required()
def delete_message(conversation_id, message_id):
    user_id = int(get_jwt_identity())
    conv = Conversation.query.get(conversation_id)
    if not conv:
        return jsonify({"error": "Conversation not found"}), 404
    if not _user_in_conversation(user_id, conv):
        return jsonify({"error": "Not a participant"}), 403

    msg = Message.query.filter_by(id=message_id, conversation_id=conversation_id).first()
    if not msg:
        return jsonify({"error": "Message not found"}), 404
    if msg.sender_id != user_id:
        return jsonify({"error": "You can only delete your own messages"}), 403

    db.session.delete(msg)
    db.session.commit()
    room = f"conversation_{conversation_id}"
    socketio.emit("message_deleted", {"message_id": message_id, "conversation_id": conversation_id}, room=room)
    return "", 204
