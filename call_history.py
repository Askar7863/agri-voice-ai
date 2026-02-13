"""
call_history.py — Track call history per farmer.

Storage layout:
    data/call_history/<farmer_id>.json   →  list of call records
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

HISTORY_DIR = os.path.join(os.path.dirname(__file__), "data", "call_history")


def _ensure_dir() -> None:
    os.makedirs(HISTORY_DIR, exist_ok=True)


def _path(farmer_id: str) -> str:
    return os.path.join(HISTORY_DIR, f"{farmer_id}.json")


def _load(farmer_id: str) -> list[dict[str, Any]]:
    path = _path(farmer_id)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(farmer_id: str, records: list[dict[str, Any]]) -> None:
    _ensure_dir()
    with open(_path(farmer_id), "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)


# ── Public API ───────────────────────────────────────────────────────────────

def add_call_record(
    farmer_id: str,
    call_sid: str,
    responses: list[dict[str, str]],
    checklist_changes: list[str] | None = None,
    duration: int | None = None,
    status: str = "completed",
) -> dict[str, Any]:
    """
    Record a completed call for a farmer.

    Returns the newly created record.
    """
    records = _load(farmer_id)
    record = {
        "call_sid": call_sid,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "duration_seconds": duration,
        "questions_asked": len(responses),
        "responses": responses,
        "checklist_changes": checklist_changes or [],
    }
    records.append(record)
    _save(farmer_id, records)
    logger.info("Saved call record %s for farmer %s", call_sid, farmer_id)
    return record


def get_call_history(farmer_id: str) -> list[dict[str, Any]]:
    """Return all call records for a farmer, newest first."""
    records = _load(farmer_id)
    records.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
    return records


def get_latest_call(farmer_id: str) -> dict[str, Any] | None:
    """Return the most recent call record, or None."""
    records = get_call_history(farmer_id)
    return records[0] if records else None


def get_call_count(farmer_id: str) -> int:
    return len(_load(farmer_id))


def delete_history(farmer_id: str) -> bool:
    path = _path(farmer_id)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False
