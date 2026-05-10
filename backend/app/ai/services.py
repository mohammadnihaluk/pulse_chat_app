import re

# Categories: personal, work, urgent, promotional
CATEGORY_KEYWORDS = {
    "urgent": ["asap", "urgent", "emergency", "critical", "immediately", "right now", "!!!"],
    "work": ["meeting", "deadline", "project", "report", "boss", "client", "office", "task"],
    "promotional": ["offer", "discount", "deal", "sale", "buy", "subscribe", "free", "limited time"],
    "personal": [],  # default
}


def categorize_message(text: str) -> str:
    possible = get_possible_categories(text, max_classes=1)
    if possible:
        return possible[0]
    if not text or not text.strip():
        return "personal"
    lower = text.lower().strip()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category == "personal":
            continue
        if any(kw in lower for kw in keywords):
            return category
    return "personal"


def get_possible_categories(text: str, max_classes: int = 2) -> list[str]:
    if not text or not text.strip():
        return []
    try:
        from app.ai.ml_categorizer import predict_possible_categories
        return predict_possible_categories(text, max_classes=max_classes)
    except Exception:
        return []


def analyze_sentiment(text: str) -> str:
    """Return sentiment: positive, negative, or neutral (stub)."""
    if not text or not text.strip():
        return "neutral"
    lower = text.lower()
    positive = ["thanks", "great", "love", "happy", "good", "awesome", "excellent", "glad", "wonderful"]
    negative = ["angry", "hate", "bad", "terrible", "sad", "sorry", "unfortunately", "disappointed", "worst"]
    pos_count = sum(1 for w in positive if w in lower)
    neg_count = sum(1 for w in negative if w in lower)
    if pos_count > neg_count:
        return "positive"
    if neg_count > pos_count:
        return "negative"
    return "neutral"


def detect_toxicity(text: str) -> tuple[bool, float]:
    """Return (is_toxic, score 0.0-1.0). Stub using simple keyword matching."""
    if not text or not text.strip():
        return False, 0.0
    lower = text.lower()
    toxic_patterns = [
        r"\b(hate|idiot|stupid|dumb|kill|ugly|worthless)\b",
        r"\b(shit|damn|hell)\b",
        # Add more patterns or replace with a real model
    ]
    score = 0.0
    for pat in toxic_patterns:
        if re.search(pat, lower):
            score = min(1.0, score + 0.4)
    return score >= 0.4, round(score, 2)


def get_smart_replies(text: str, context_messages: list[str] = None) -> list[str]:
    context_messages = context_messages or []
    text = (text or "").strip()
    # No context = start of conversation: greeting options
    if not context_messages and not text:
        from app.ai.hf_client import DEFAULT_GREETINGS
        return list(DEFAULT_GREETINGS)[:6]
    if not context_messages:
        from app.ai.hf_client import DEFAULT_GREETINGS
        return list(DEFAULT_GREETINGS)[:5]

    # With context: try Hugging Face first, then rule-based
    try:
        from app.ai.hf_client import get_ai_reply_suggestions
        ai_suggestions = get_ai_reply_suggestions(context_messages, text or "")
        if ai_suggestions:
            return ai_suggestions[:5]
    except Exception:
        pass

    lower = text.lower()
    suggestions = []
    # Questions
    if "?" in text or " how " in lower or " what " in lower or " when " in lower or " where " in lower:
        suggestions.extend([
            "I'll check and get back to you.",
            "Let me think about it.",
            "Good question! I'll look into it.",
            "Not sure yet — I'll confirm soon.",
        ])
    if "thanks" in lower or "thank you" in lower or "thx" in lower:
        suggestions.extend(["You're welcome!", "Anytime.", "Glad to help!", "Happy to!"])
    if "meeting" in lower or " meet " in lower or " when " in lower:
        suggestions.extend(["I'll be there.", "Can we do tomorrow?", "Let me confirm and get back to you."])
    if "sorry" in lower or "apolog" in lower:
        suggestions.extend(["No worries!", "It's okay.", "Don't worry about it."])
    if "help" in lower or " need " in lower:
        suggestions.extend(["I can help with that.", "Sure, what do you need?", "On it."])
    if "yes" in lower or " sure " in lower or " ok " in lower or "okay" in lower:
        suggestions.extend(["Great!", "Sounds good.", "Perfect."])
    if "how are you" in lower or "how're you" in lower or "how r u" in lower:
        suggestions.extend(["I'm good, thanks!", "Doing well! How about you?", "All good here."])
    if "hello" in lower or " hi " in lower or "hey" in lower or "good morning" in lower or "good evening" in lower:
        suggestions.extend(["Hi there!", "Hello! How are you?", "Hey! What's up?"])
    if "bye" in lower or "goodbye" in lower or "see you" in lower:
        suggestions.extend(["Bye! Talk later.", "See you!", "Take care."])
    if "busy" in lower or "work" in lower or "meeting" in lower:
        suggestions.extend(["No problem, message when you're free.", "Got it, catch you later.", "Sure, good luck!"])
    if not suggestions:
        suggestions = ["Okay", "Sure", "Got it", "Sounds good", "Will do"]
    return list(dict.fromkeys(suggestions))[:5]


def process_message_ai(text: str) -> dict:
    possible_categories = get_possible_categories(text, max_classes=2)
    category = possible_categories[0] if possible_categories else categorize_message(text)
    is_toxic, toxicity_score = detect_toxicity(text)
    return {
        "category": category,
        "possible_categories": possible_categories,
        "is_toxic": is_toxic,
        "toxicity_score": toxicity_score,
    }
