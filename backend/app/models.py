"""SQLAlchemy models for SQLite database."""
import json
from datetime import datetime
from app import db


class User(db.Model):
    """User account for authentication and messaging."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Profile (editable; email is not)
    age = db.Column(db.Integer, nullable=True)
    gender = db.Column(db.String(20), nullable=True)  # e.g. male, female, other, prefer_not_to_say
    avatar_url = db.Column(db.String(512), nullable=True)  # CDN URL for placeholder avatar

    # Relationships
    participations = db.relationship("ConversationParticipant", back_populates="user", cascade="all, delete-orphan")
    messages = db.relationship("Message", back_populates="sender", foreign_keys="Message.sender_id")

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "age": self.age,
            "gender": self.gender,
            "avatar_url": self.avatar_url,
        }


class Conversation(db.Model):
    """Chat conversation: direct (1-to-1) or group."""
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(20), nullable=False)  # 'direct' or 'group'
    name = db.Column(db.String(120), nullable=True)  # For group chats
    image_url = db.Column(db.String(512), nullable=True)  # Group image/avatar
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    participants = db.relationship("ConversationParticipant", back_populates="conversation", cascade="all, delete-orphan")
    messages = db.relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

    def to_dict(self, include_participants=True, include_messages=False):
        d = {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "image_url": self.image_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_participants:
            d["participants"] = [p.to_dict() for p in self.participants]
        if include_messages:
            d["messages"] = [m.to_dict() for m in self.messages]
        return d


class ConversationParticipant(db.Model):
    """Many-to-many: users in a conversation."""
    __tablename__ = "conversation_participants"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

    conversation = db.relationship("Conversation", back_populates="participants")
    user = db.relationship("User", back_populates="participations")

    __table_args__ = (db.UniqueConstraint("conversation_id", "user_id", name="uq_conversation_user"),)

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "user_id": self.user_id,
            "user": self.user.to_dict() if self.user else None,
            "joined_at": self.joined_at.isoformat() if self.joined_at else None,
        }


class Message(db.Model):
    """Single message in a conversation."""
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # AI metadata (populated by backend services)
    category = db.Column(db.String(50), nullable=True)   # primary predicted category
    possible_categories = db.Column(db.Text, nullable=True)  # JSON list of up to 2 predicted classes, e.g. ["work","urgent"]
    sentiment = db.Column(db.String(50), nullable=True) # positive, negative, neutral, etc.
    is_toxic = db.Column(db.Boolean, default=False, nullable=True)
    toxicity_score = db.Column(db.Float, nullable=True)

    conversation = db.relationship("Conversation", back_populates="messages")
    sender = db.relationship("User", back_populates="messages", foreign_keys=[sender_id])
    reactions = db.relationship("MessageReaction", back_populates="message", cascade="all, delete-orphan")

    def to_dict(self):
        possible = []
        if self.possible_categories:
            try:
                possible = json.loads(self.possible_categories)
                if not isinstance(possible, list):
                    possible = []
            except (TypeError, json.JSONDecodeError):
                possible = []
        # Aggregate reactions: [{ emoji, count, user_ids }]
        reaction_map = {}
        for r in self.reactions:
            key = r.emoji or "👍"
            if key not in reaction_map:
                reaction_map[key] = {"emoji": key, "count": 0, "user_ids": []}
            reaction_map[key]["count"] += 1
            reaction_map[key]["user_ids"].append(r.user_id)
        reactions_list = list(reaction_map.values())
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "sender_id": self.sender_id,
            "sender": self.sender.to_dict() if self.sender else None,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "category": self.category,
            "possible_categories": possible[:2],
            "is_toxic": self.is_toxic,
            "toxicity_score": self.toxicity_score,
            "reactions": reactions_list,
        }


class ConversationReadState(db.Model):
    __tablename__ = "conversation_read_states"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    last_read_message_id = db.Column(db.Integer, db.ForeignKey("messages.id"), nullable=True)
    read_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "conversation_id", name="uq_read_state_user_conv"),)


class MessageReaction(db.Model):
    __tablename__ = "message_reactions"

    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey("messages.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    emoji = db.Column(db.String(20), nullable=False, default="👍")

    message = db.relationship("Message", back_populates="reactions")

    __table_args__ = (db.UniqueConstraint("message_id", "user_id", "emoji", name="uq_reaction_message_user_emoji"),)
