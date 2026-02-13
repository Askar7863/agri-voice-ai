"""
llm_processor.py — OpenAI / LLM integration for analysing caller responses.

Sends the caller's spoken answer (plus question context) to an LLM and
returns structured analysis:  sentiment, follow-up decision, and notes.

If LLM_ENABLED is False or the API key is missing the module gracefully
returns a no-op result so the rest of the system keeps working.
"""

import json
import logging
from typing import Any

from openai import OpenAI

from config import LLM_ENABLED, LLM_MODEL, OPENAI_API_KEY

logger = logging.getLogger(__name__)

# ── Lazy OpenAI client ───────────────────────────────────────────────────────
_client: OpenAI | None = None


def _get_client() -> OpenAI | None:
    """Return a cached OpenAI client, or None when credentials are absent."""
    global _client
    if _client is None and OPENAI_API_KEY:
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


# ── Public API ───────────────────────────────────────────────────────────────

def analyse_response(
    question: str,
    answer: str,
    conversation_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Send the Q&A pair to the LLM and get back structured analysis.

    Returns a dict like:
        {
            "sentiment": "positive" | "negative" | "neutral",
            "follow_up_needed": true | false,
            "suggested_next_question": "..." | null,
            "notes": "free-form insight"
        }

    On failure or when LLM is disabled, returns a safe default.
    """
    if not LLM_ENABLED:
        logger.debug("LLM disabled — skipping analysis")
        return _default_analysis()

    client = _get_client()
    if client is None:
        logger.warning("OpenAI API key not set — skipping LLM analysis")
        return _default_analysis()

    try:
        return _call_llm(client, question, answer, conversation_history or [])
    except Exception:
        logger.exception("LLM analysis failed for Q='%s'", question)
        return _default_analysis()


def decide_next_question(
    current_index: int,
    questions: list,
    last_answer: str,
    analysis: dict[str, Any],
) -> int | None:
    """
    Decide which question index to ask next.

    By default this simply advances sequentially.  However, if the LLM
    analysis includes a suggested_next_question *and* it matches one of
    the remaining questions, we jump to it.

    Returns None when all questions are exhausted.
    """
    next_index = current_index + 1

    # If the LLM suggests a specific next question, try to match it
    suggested = analysis.get("suggested_next_question")
    if suggested:
        for idx, q in enumerate(questions):
            q_text = q["prompt"] if isinstance(q, dict) else q
            if idx > current_index and suggested.strip().lower() in q_text.lower():
                logger.info("LLM redirected flow → Q[%d]: %s", idx, q_text)
                return idx

    # Default sequential advance
    if next_index < len(questions):
        return next_index
    return None  # All questions done


# ── Internal helpers ─────────────────────────────────────────────────────────

def _call_llm(
    client: OpenAI,
    question: str,
    answer: str,
    history: list[dict[str, str]],
) -> dict[str, Any]:
    """Perform the actual OpenAI chat-completion request."""
    system_prompt = (
        "You are an AI assistant analysing phone-call responses. "
        "Given a question and a caller's spoken answer, return a JSON object with: "
        '"sentiment" (positive/negative/neutral), '
        '"follow_up_needed" (boolean), '
        '"suggested_next_question" (string or null), '
        '"notes" (brief insight). '
        "Respond ONLY with valid JSON, no markdown fences."
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

    # Optionally include prior conversation for richer context
    for entry in history:
        messages.append({
            "role": "user",
            "content": f"Q: {entry['question']}\nA: {entry['answer']}",
        })

    messages.append({
        "role": "user",
        "content": f"Current question: {question}\nCaller's answer: {answer}",
    })

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=300,
    )

    raw = response.choices[0].message.content.strip()
    logger.debug("LLM raw response: %s", raw)
    result = json.loads(raw)
    return result


def _default_analysis() -> dict[str, Any]:
    """Fallback when LLM is unavailable or disabled."""
    return {
        "sentiment": "neutral",
        "follow_up_needed": False,
        "suggested_next_question": None,
        "notes": "LLM analysis skipped",
    }
