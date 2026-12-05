"""Tiny OpenRouter client. The API key lives only on the server (never in the app or the repo)."""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


class AiUnavailable(Exception):
    """The AI provider is not configured, timed out, or returned something unusable."""


def chat(messages: list[dict]) -> str:
    key = settings.OPENROUTER_API_KEY
    if not key:
        raise AiUnavailable("OPENROUTER_API_KEY is not set")
    body = json.dumps({"model": settings.OPENROUTER_MODEL, "messages": messages, "max_tokens": 900}).encode()
    req = urllib.request.Request(
        settings.OPENROUTER_URL, data=body, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "EXAMORA"},
    )
    try:
        with urllib.request.urlopen(req, timeout=settings.AI_TIMEOUT_SECONDS) as resp:  # noqa: S310 (fixed https URL)
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("AI call failed: %s", type(exc).__name__)  # never log the key or the student's text
        raise AiUnavailable(type(exc).__name__) from exc
    if not isinstance(text, str) or not text.strip():
        raise AiUnavailable("empty reply")
    return text.strip()
