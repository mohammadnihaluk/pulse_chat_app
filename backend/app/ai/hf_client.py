import os
import re
import time
import requests

DEFAULT_GREETINGS = [
    "Hello",
    "Hi",
    "Hey",
    "Hi there",
    "Hey there",
    "Good to see you",
    "How are you?",
]

HF_API = "https://api-inference.huggingface.co/models"
REPLY_MODEL = "google/flan-t5-small"
SUMMARIZE_MODEL = "sshleifer/distilbart-cnn-6-6"


def _get_token():
    return os.environ.get("HUGGINGFACE_API_TOKEN") or ""


def _parse_summary_response(data) -> str:
    if isinstance(data, list) and len(data) > 0:
        first = data[0]
        if isinstance(first, str):
            return first.strip()
        if isinstance(first, dict):
            if "summary_text" in first:
                return (first.get("summary_text") or "").strip()
            if "generated_text" in first:
                return (first.get("generated_text") or "").strip()
    if isinstance(data, dict):
        if "summary_text" in data:
            return (data.get("summary_text") or "").strip()
        if "generated_text" in data:
            return (data.get("generated_text") or "").strip()
    return ""


def _call_hf(model: str, payload: dict, max_length: int = 120, wait_for_model: bool = False) -> str:
    token = _get_token()
    if not token:
        return ""
    url = f"{HF_API}/{model}"
    if wait_for_model:
        url += "?wait_for_model=true"
    headers = {"Authorization": f"Bearer {token}"}
    if "parameters" not in payload:
        payload["parameters"] = {}
    payload["parameters"]["max_length"] = max_length
    try:
        timeout = 90 if wait_for_model else 30
        r = requests.post(url, json=payload, headers=headers, timeout=timeout)
        data = r.json() if r.content else {}
        # 503 + model loading: retry with wait_for_model
        if r.status_code == 503 and isinstance(data, dict) and "error" in data:
            err = (data.get("error") or "").lower()
            if "loading" in err and not wait_for_model:
                time.sleep(min(data.get("estimated_time", 20), 45))
                return _call_hf(model, payload, max_length, wait_for_model=True)
            return ""
        if r.status_code != 200:
            return ""
        if isinstance(data, dict) and "error" in data:
            return ""
        return _parse_summary_response(data)
    except Exception:
        return ""


def get_ai_reply_suggestions(context_messages: list[str], last_message: str) -> list[str]:
    if not last_message and not context_messages:
        return []
    context = "\n".join(context_messages[-6:]) if context_messages else ""
    if context:
        prompt = (
            f"Someone said: \"{last_message}\"\n"
            "Reply naturally and briefly. Give 3 different short replies, one per line. "
            "Friendly and conversational. No quotes, no numbering. Example format:\n"
            "Sure, sounds good!\nI'll get back to you.\nLet me check."
        )
    else:
        prompt = (
            "Start a chat. Give 3 short friendly opening lines, one per line. "
            "No numbering. Example: Hi!\nHello, how are you?\nHey there!"
        )
    out = _call_hf(REPLY_MODEL, {"inputs": prompt}, max_length=100)
    if not out:
        return []
    lines = []
    for line in re.split(r"[\n.]", out):
        line = line.strip().strip('"\'')
        if line and len(line) < 55 and len(line) > 1:
            if not re.match(r"^(reply|suggest|example|line \d|\d+[.)]\s*)", line.lower()):
                lines.append(line)
    return list(dict.fromkeys(lines))[:5]


def _extractive_fallback(text: str, max_lines: int = 8, max_len: int = 600) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return "No content to summarize."
    if len(lines) <= max_lines:
        summary = "\n".join(lines)
    else:
        summary = "\n".join(lines[: max_lines - 1]) + "\n… (" + str(len(lines)) + " messages in total)"
    if len(summary) > max_len:
        summary = summary[: max_len - 20].rstrip() + "\n…"
    return "Brief summary:\n\n" + summary


def _narrative_fallback(message_list: list[dict], max_len: int = 560) -> str:
    if not message_list:
        return "No messages to summarize."
    n = len(message_list)
    names = list(dict.fromkeys(m.get("sender_name") or "Someone" for m in message_list if m.get("sender_name")))
    if not names:
        names = ["Someone"]
    participants = " and ".join(names[:3]) + (" and others" if len(names) > 3 else "")
    categories = list(dict.fromkeys(m.get("category") for m in message_list if m.get("category")))
    topic_line = " Topics: " + ", ".join(c.replace("_", " ") for c in categories) + "." if categories else ""

    lines = [f"Conversation between {participants} ({n} message{'s' if n != 1 else ''}).{topic_line}"]

    first_content = (message_list[0].get("content") or "").strip()
    if first_content:
        short = first_content[:70] + ("…" if len(first_content) > 70 else "")
        lines.append(f"Started with: \"{short}\"")

    work_or_question = [
        m for m in message_list
        if (m.get("category") or "").lower() in ("work", "question") and (m.get("content") or "").strip()
    ]
    if work_or_question:
        content = (work_or_question[0].get("content") or "").strip()
        if content != first_content:
            key = content[:75] + ("…" if len(content) > 75 else "")
            lines.append(f"Key point: \"{key}\"")

    if n > 2:
        last_content = (message_list[-1].get("content") or "").strip()
        if last_content and last_content != first_content and (not work_or_question or last_content != (work_or_question[0].get("content") or "").strip()):
            last_short = last_content[:70] + ("…" if len(last_content) > 70 else "")
            lines.append(f"Ended with: \"{last_short}\"")

    result = "\n\n".join(lines)
    if len(result) > max_len:
        result = result[: max_len - 20].rstrip() + "…"
    return result


def summarize_chat(messages_text: str, message_list: list[dict] | None = None) -> str:
    text = (messages_text or "").strip()
    if not text or len(text) < 50:
        return "Not enough content to summarize (need at least ~50 characters)."

    if not _get_token():
        if message_list:
            return _narrative_fallback(message_list) + (
                "\n\n(Set HUGGINGFACE_API_TOKEN on the server for AI-generated summaries.)"
            )
        return _extractive_fallback(text, max_lines=10, max_len=500) + (
            "\n\n(Set HUGGINGFACE_API_TOKEN on the server for AI-generated summaries.)"
        )

    out = _call_hf(SUMMARIZE_MODEL, {"inputs": text[:4000]}, max_length=150)
    if out:
        return out
    if message_list:
        return _narrative_fallback(message_list)
    return _extractive_fallback(text)
