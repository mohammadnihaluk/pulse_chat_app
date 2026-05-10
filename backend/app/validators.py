import re

# Email: simple but strict format
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

# Username: letters, digits, underscore only; 2–80 chars (matches DB)
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{2,80}$")

# Password length limits (bcrypt has 72-byte limit; we cap earlier)
PASSWORD_MIN_LEN = 6
PASSWORD_MAX_LEN = 128

# Age range
AGE_MIN = 10
AGE_MAX = 90

# Allowed gender values (and empty for "prefer not to say")
ALLOWED_GENDERS = frozenset({"male", "female", "other", "prefer_not_to_say", ""})

AVATAR_CDN_PREFIX = "https://cdn.jsdelivr.net/gh/alohe/avatars/png/"


def validate_email(value: str) -> tuple[bool, str]:
    """Return (valid, error_message)."""
    if not value or not value.strip():
        return False, "Email is required"
    v = value.strip().lower()
    if len(v) > 120:
        return False, "Email is too long"
    if not EMAIL_RE.match(v):
        return False, "Invalid email format"
    return True, ""


def validate_password(value: str) -> tuple[bool, str]:
    """Return (valid, error_message)."""
    if not value:
        return False, "Password is required"
    if len(value) < PASSWORD_MIN_LEN:
        return False, f"Password must be at least {PASSWORD_MIN_LEN} characters"
    if len(value) > PASSWORD_MAX_LEN:
        return False, f"Password must be at most {PASSWORD_MAX_LEN} characters"
    return True, ""


def validate_username(value: str) -> tuple[bool, str]:
    """Return (valid, error_message)."""
    if not value or not value.strip():
        return False, "Username is required"
    v = value.strip()
    if len(v) < 2:
        return False, "Username must be at least 2 characters"
    if len(v) > 80:
        return False, "Username must be at most 80 characters"
    if not USERNAME_RE.match(v):
        return False, "Username may only contain letters, numbers and underscore"
    return True, ""


def validate_age(value) -> tuple[bool, str]:
    """Value can be None, int, or string. Return (valid, error_message)."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return True, ""  # optional
    try:
        n = int(value)
        if n < AGE_MIN or n > AGE_MAX:
            return False, f"Age must be between {AGE_MIN} and {AGE_MAX}"
        return True, ""
    except (TypeError, ValueError):
        return False, "Age must be a number"


def validate_gender(value) -> tuple[bool, str]:
    """Return (valid, error_message). Empty is allowed."""
    if value is None:
        return True, ""
    v = str(value).strip().lower()
    if v not in ALLOWED_GENDERS:
        return False, "Invalid gender value"
    return True, ""


def validate_avatar_url(value) -> tuple[bool, str]:
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return True, ""
    v = str(value).strip()
    if len(v) > 512:
        return False, "Avatar URL is too long"
    if not v.startswith(AVATAR_CDN_PREFIX):
        return False, "Avatar must be from the allowed avatar set"
    if "?" in v or "#" in v:
        return False, "Invalid avatar URL"
    return True, ""
