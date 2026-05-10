"""Delete all conversations and messages from the database. Users are kept."""
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BACKEND_DIR)
sys.path.insert(0, BACKEND_DIR)

from app import create_app, db
from app.models import Message, ConversationParticipant, Conversation

app = create_app()
with app.app_context():
    deleted_messages = Message.query.delete()
    deleted_participants = ConversationParticipant.query.delete()
    deleted_convos = Conversation.query.delete()
    db.session.commit()
    print(f"Deleted: {deleted_messages} messages, {deleted_participants} participants, {deleted_convos} conversations.")
    print("All chats cleared. Users are unchanged.")
