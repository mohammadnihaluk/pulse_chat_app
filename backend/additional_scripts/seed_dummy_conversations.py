"""Create dummy direct conversations with 5–10+ messages between test users."""

import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BACKEND_DIR)
sys.path.insert(0, BACKEND_DIR)

from app import create_app, db
from app.models import User, Conversation, ConversationParticipant, Message


# Message sets for each conversation pair. Each tuple: (content, category).
# Test User 1 <-> Test User 2
MESSAGES_1_2 = [
    ("Hi! How are you?", "greeting"),
    ("Hey! I'm good, thanks. What about you?", "casual_chat"),
    ("Doing well. Are you free for a quick call later?", "question"),
    ("Yes, after 4 PM works. What's it about?", "question"),
    ("Just wanted to discuss the project deadline.", "work"),
    ("Sure, let's sync then. Send me a calendar invite.", "work"),
    ("Will do. Talk soon!", "casual_chat"),
    ("Sounds good. Bye!", "casual_chat"),
    ("Actually one more thing – can you review the doc?", "work"),
    ("Sure, I'll take a look by tomorrow.", "casual_chat"),
]

# Test User 1 <-> Test User 3
MESSAGES_1_3 = [
    ("Good morning!", "greeting"),
    ("Morning! Did you see the meeting notes?", "question"),
    ("Not yet. I'll check after lunch.", "personal_update"),
    ("No rush. The client feedback is in there.", "work"),
    ("Thanks for the heads up.", "casual_chat"),
    ("No problem. Let me know if you have questions.", "casual_chat"),
    ("Sure thing.", "casual_chat"),
    ("Have a good one!", "casual_chat"),
    ("We should plan the sprint review.", "work"),
    ("Good idea. How about Friday 2 PM?", "question"),
    ("Works for me. I'll send an invite.", "casual_chat"),
]

# Test User 2 <-> Test User 3
MESSAGES_2_3 = [
    ("Hey, are you coming to the team lunch tomorrow?", "question"),
    ("Yes! What time?", "question"),
    ("12:30 at the usual place.", "social_plan"),
    ("Perfect, I'll be there.", "casual_chat"),
    ("Great. See you then!", "casual_chat"),
    ("Don't forget to bring your laptop for the demo.", "work"),
    ("Got it, will do.", "casual_chat"),
    ("Cool. Catch you later!", "casual_chat"),
    ("Quick question – is the report ready?", "question"),
    ("Almost. I'll share it by EOD.", "work"),
    ("Thanks!", "casual_chat"),
]


def get_or_create_direct_conversation(user_a_id: int, user_b_id: int):
    """Get existing direct conversation between two users or create one."""
    # Find conversations where both users participate
    part_a = ConversationParticipant.query.filter_by(user_id=user_a_id).all()
    part_b = ConversationParticipant.query.filter_by(user_id=user_b_id).all()
    conv_ids_a = {p.conversation_id for p in part_a}
    conv_ids_b = {p.conversation_id for p in part_b}
    common = conv_ids_a & conv_ids_b
    for cid in common:
        conv = Conversation.query.get(cid)
        if conv and conv.type == "direct":
            return conv
    conv = Conversation(type="direct", name=None)
    db.session.add(conv)
    db.session.flush()
    db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=user_a_id))
    db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=user_b_id))
    return conv


def add_messages(conv_id: int, user_a_id: int, user_b_id: int, messages_with_category: list, start_index: int = 0):
    for i, (content, category) in enumerate(messages_with_category):
        sender_id = user_a_id if (start_index + i) % 2 == 0 else user_b_id
        msg = Message(
            conversation_id=conv_id,
            sender_id=sender_id,
            content=content,
            category=category,
            possible_categories=json.dumps([category]),
        )
        db.session.add(msg)


app = create_app()

CONVERSATION_PAIRS = [
    (1, 2, MESSAGES_1_2),   # Test User 1 <-> Test User 2
    (1, 3, MESSAGES_1_3),   # Test User 1 <-> Test User 3
    (2, 3, MESSAGES_2_3),   # Test User 2 <-> Test User 3
]

with app.app_context():
    user_ids = {u.id: u for u in User.query.filter(User.id.in_([1, 2, 3])).all()}
    if len(user_ids) < 3:
        print("Need Test User 1, 2, and 3. Run seed_test_users.py first.")
        sys.exit(1)

    for uid_a, uid_b, message_set in CONVERSATION_PAIRS:
        u1, u2 = user_ids.get(uid_a), user_ids.get(uid_b)
        if not u1 or not u2:
            print(f"Skipping pair ({uid_a}, {uid_b}): user(s) not found.")
            continue
        conv = get_or_create_direct_conversation(u1.id, u2.id)
        existing_count = Message.query.filter_by(conversation_id=conv.id).count()
        if existing_count >= len(message_set):
            print(f"Conversation {conv.id} ({u1.username} – {u2.username}) already has {existing_count} messages, skip.")
            continue
        to_add = message_set[existing_count:] if existing_count > 0 else message_set
        if to_add:
            add_messages(conv.id, u1.id, u2.id, to_add, start_index=existing_count)
            print(f"Added {len(to_add)} messages to conversation {conv.id} ({u1.username} – {u2.username}).")

    db.session.commit()
    print("Done. Dummy conversations (Test User 1, 2, 3 with each other) created.")
