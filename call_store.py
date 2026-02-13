"""
call_store.py — Persistence layer for call session state and responses.

Each active call gets an in-memory session (question index, retries, answers).
When a call ends the full record is flushed to a JSON file under call_data/.
"""

import json
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any

from config import CALL_DATA_DIR, QUESTIONS

logger = logging.getLogger(__name__)

# ── Thread-safe in-memory store keyed by CallSid ─────────────────────────────
_lock = threading.Lock()
_sessions: dict[str, dict[str, Any]] = {}


# ── Session helpers ──────────────────────────────────────────────────────────

def create_session(call_sid: str, to_number: str) -> dict[str, Any]:
    """Initialise a fresh call session."""
    session = {
        "call_sid": call_sid,
        "to_number": to_number,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "question_index": 0,
        "retry_count": 0,
        "questions": list(QUESTIONS),          # snapshot so runtime edits are safe
        "responses": [],                       # list of {question, answer, timestamp}
        "llm_analyses": [],                    # optional LLM outputs per answer
        "status": "in-progress",
    }
    with _lock:
        _sessions[call_sid] = session
    logger.info("Session created for CallSid=%s  to=%s", call_sid, to_number)
    return session


def get_session(call_sid: str) -> dict[str, Any] | None:
    """Return the session dict (or None if not found)."""
    with _lock:
        return _sessions.get(call_sid)


def update_session(call_sid: str, **kwargs: Any) -> None:
    """Merge arbitrary key-value updates into the session."""
    with _lock:
        session = _sessions.get(call_sid)
        if session:
            session.update(kwargs)


def add_response(call_sid: str, question: str, answer: str) -> None:
    """Append a question-answer pair to the session's response list."""
    entry = {
        "question": question,
        "answer": answer,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with _lock:
        session = _sessions.get(call_sid)
        if session:
            session["responses"].append(entry)
    logger.info("Response saved  CallSid=%s  Q='%s'  A='%s'", call_sid, question, answer)


def add_llm_analysis(call_sid: str, analysis: dict) -> None:
    """Store an LLM analysis result for the most recent answer."""
    with _lock:
        session = _sessions.get(call_sid)
        if session:
            session["llm_analyses"].append(analysis)


def advance_question(call_sid: str) -> int:
    """Move to the next question; reset retries. Returns new index."""
    with _lock:
        session = _sessions.get(call_sid)
        if session:
            session["question_index"] += 1
            session["retry_count"] = 0
            return session["question_index"]
    return -1


def increment_retry(call_sid: str) -> int:
    """Increment and return the current retry count."""
    with _lock:
        session = _sessions.get(call_sid)
        if session:
            session["retry_count"] += 1
            return session["retry_count"]
    return -1


def finish_session(call_sid: str, status: str = "completed") -> None:
    """Mark session finished and persist to disk as JSON."""
    with _lock:
        session = _sessions.get(call_sid)
        if not session:
            logger.warning("finish_session: no session for CallSid=%s", call_sid)
            return
        session["status"] = status
        session["ended_at"] = datetime.now(timezone.utc).isoformat()

    _persist(session)

    # Remove from memory
    with _lock:
        _sessions.pop(call_sid, None)
    logger.info("Session finished  CallSid=%s  status=%s", call_sid, status)


# ── Disk persistence ────────────────────────────────────────────────────────

def _persist(session: dict[str, Any]) -> None:
    """Write a session dict to a JSON file named after the CallSid."""
    os.makedirs(CALL_DATA_DIR, exist_ok=True)
    filepath = os.path.join(CALL_DATA_DIR, f"{session['call_sid']}.json")
    try:
        with open(filepath, "w", encoding="utf-8") as fh:
            json.dump(session, fh, indent=2, ensure_ascii=False)
        logger.info("Session persisted to %s", filepath)
    except OSError:
        logger.exception("Failed to persist session %s", session["call_sid"])
