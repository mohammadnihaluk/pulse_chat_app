"""WebSocket event handlers for real-time messaging, typing, read receipts."""
from flask_jwt_extended import decode_token
from flask_socketio import join_room, leave_room, emit
from app import socketio
from app.models import ConversationParticipant, User


def _get_user_from_token(token):
    """Return (user_id, username) or (None, None)."""
    if not token:
        return None, None
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            return None, None
        user = User.query.get(int(user_id))
        return (user.id, user.username) if user else (None, None)
    except Exception:
        return None, None


@socketio.on("connect")
def handle_connect():
    pass


@socketio.on("disconnect")
def handle_disconnect():
    """Client disconnected."""
    pass


@socketio.on("join_conversation")
def handle_join_conversation(data):
    """Join a conversation room. data: { conversation_id, access_token }."""
    conversation_id = data.get("conversation_id")
    token = data.get("access_token")
    if not conversation_id or not token:
        return
    user_id, _ = _get_user_from_token(token)
    if not user_id:
        return
    part = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    if not part:
        return
    room = f"conversation_{conversation_id}"
    join_room(room)


@socketio.on("leave_conversation")
def handle_leave_conversation(data):
    """Leave a conversation room."""
    conversation_id = data.get("conversation_id")
    if conversation_id:
        room = f"conversation_{conversation_id}"
        leave_room(room)


@socketio.on("typing_start")
def handle_typing_start(data):
    conversation_id = data.get("conversation_id")
    token = data.get("access_token")
    if not conversation_id or not token:
        return
    user_id, username = _get_user_from_token(token)
    if not user_id:
        return
    part = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=user_id).first()
    if not part:
        return
    room = f"conversation_{conversation_id}"
    emit("user_typing", {"user_id": user_id, "username": username or "Someone", "conversation_id": conversation_id}, room=room, include_self=False)


@socketio.on("typing_stop")
def handle_typing_stop(data):
    """Broadcast to room that user stopped typing."""
    conversation_id = data.get("conversation_id")
    token = data.get("access_token")
    if not conversation_id or not token:
        return
    user_id, username = _get_user_from_token(token)
    if not user_id:
        return
    room = f"conversation_{conversation_id}"
    emit("user_stopped_typing", {"user_id": user_id, "conversation_id": conversation_id}, room=room, include_self=False)
