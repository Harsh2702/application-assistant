"""All Groq calls go through here: one at a time, few tokens, and a clean stop at the limit."""
import re
import threading
import time

from groq import RateLimitError
from langchain_groq import ChatGroq

from app.config import GROQ_API_KEY, GROQ_MODEL

MAX_WAIT = 75          # seconds; a longer wait means the daily limit, so stop instead
_lock = threading.Lock()
_blocked_until = 0.0
tokens_used = 0        # since the scorer started


class LimitReached(Exception):
    """Groq will not accept more requests for a while."""


def blocked() -> bool:
    return time.time() < _blocked_until


def _invoke(prompt: str, max_tokens: int):
    llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0, max_retries=0,
                   reasoning_effort="low", max_tokens=max_tokens)
    return llm.bind(response_format={"type": "json_object"}).invoke(prompt)


def _retry_after(error: RateLimitError) -> float:
    try:
        return float(error.response.headers.get("retry-after", 60))
    except (AttributeError, ValueError):
        return 60.0


def call_llm(prompt: str, max_tokens: int = 1200) -> str:
    global _blocked_until, tokens_used
    with _lock:
        for attempt in range(4):
            if blocked():
                raise LimitReached("Groq limit reached")
            try:
                reply = _invoke(prompt, max_tokens)
                tokens_used += (reply.usage_metadata or {}).get("total_tokens", 0)
                return reply.content
            except RateLimitError as error:
                wait = _retry_after(error)
                daily = re.search(r"per day|\b[TR]PD\b", str(error))
                if daily or wait > MAX_WAIT or attempt == 3:
                    _blocked_until = time.time() + max(wait, 600)
                    raise LimitReached("Groq limit reached") from error
                time.sleep(wait + 1)
