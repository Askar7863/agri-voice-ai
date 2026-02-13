"""
checklist_store.py — Persist and manage per-farmer checklists as JSON files.

Storage layout:
    data/checklists/<farmer_id>.json
"""

import json
import logging
import os
from typing import Any

from checklist_engine import generate_initial_checklist, update_checklist_from_responses

logger = logging.getLogger(__name__)

CHECKLIST_DIR = os.path.join(os.path.dirname(__file__), "data", "checklists")


def _ensure_dir() -> None:
    os.makedirs(CHECKLIST_DIR, exist_ok=True)


def _path(farmer_id: str) -> str:
    return os.path.join(CHECKLIST_DIR, f"{farmer_id}.json")


# ── CRUD ─────────────────────────────────────────────────────────────────────

def generate_checklist(farmer: dict[str, Any]) -> list[dict[str, Any]]:
    """Generate (or regenerate) a full checklist from the farmer's profile and save it."""
    items = generate_initial_checklist(farmer)
    _save(farmer["id"], items)
    logger.info("Checklist generated and saved for farmer %s (%d items)", farmer["id"], len(items))
    return items


def get_checklist(farmer_id: str) -> list[dict[str, Any]] | None:
    """Load checklist for a farmer.  Returns None if not yet generated."""
    path = _path(farmer_id)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def update_item(farmer_id: str, item_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    """
    Update a single checklist item by ID.

    ``updates`` may include: status, priority, notes, due_date.
    Returns the updated item, or None if not found.
    """
    items = get_checklist(farmer_id)
    if items is None:
        return None

    for item in items:
        if item.get("id") == item_id:
            for key in ("status", "priority", "notes", "due_date"):
                if key in updates:
                    item[key] = updates[key]
            _save(farmer_id, items)
            logger.info("Updated item %s for farmer %s", item_id, farmer_id)
            return item
    return None


def add_items(farmer_id: str, new_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Append new items to an existing checklist.  Auto-assigns IDs."""
    items = get_checklist(farmer_id) or []
    max_id = 0
    for i in items:
        try:
            max_id = max(max_id, int(i["id"].split("_")[1]))
        except (ValueError, IndexError):
            pass

    for t in new_items:
        max_id += 1
        t["id"] = f"ck_{max_id:03d}"
        items.append(t)

    _save(farmer_id, items)
    logger.info("Added %d items to checklist for farmer %s", len(new_items), farmer_id)
    return items


def apply_call_responses(
    farmer_id: str,
    call_responses: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Apply call responses to the farmer's checklist.
    Returns (updated_items, change_log).
    """
    items = get_checklist(farmer_id)
    if items is None:
        return [], ["No checklist found for this farmer"]

    updated, changes = update_checklist_from_responses(items, call_responses)
    _save(farmer_id, updated)
    return updated, changes


def recalculate_checklist(farmer: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Regenerate checklist but preserve statuses of items that were already
    marked done / skipped.
    """
    old_items = get_checklist(farmer["id"]) or []
    old_status: dict[str, dict[str, Any]] = {}
    for item in old_items:
        if item.get("status") in ("done", "skipped", "in_progress"):
            old_status[item["task"]] = {
                "status": item["status"],
                "notes": item.get("notes", ""),
            }

    new_items = generate_initial_checklist(farmer)
    for item in new_items:
        saved = old_status.get(item["task"])
        if saved:
            item["status"] = saved["status"]
            item["notes"] = saved["notes"]

    _save(farmer["id"], new_items)
    logger.info("Recalculated checklist for farmer %s (%d items, %d preserved)",
                farmer["id"], len(new_items), len(old_status))
    return new_items


def delete_checklist(farmer_id: str) -> bool:
    path = _path(farmer_id)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def get_checklist_stats(farmer_id: str) -> dict[str, Any]:
    """Return summary statistics about a farmer's checklist."""
    items = get_checklist(farmer_id)
    if items is None:
        return {"total": 0, "pending": 0, "done": 0, "at_risk": 0, "in_progress": 0, "skipped": 0}

    stats = {"total": len(items), "pending": 0, "done": 0, "at_risk": 0, "in_progress": 0, "skipped": 0}
    for item in items:
        s = item.get("status", "pending")
        if s in stats:
            stats[s] += 1
        else:
            stats["pending"] += 1
    return stats


# ── Internal ─────────────────────────────────────────────────────────────────

def _save(farmer_id: str, items: list[dict[str, Any]]) -> None:
    _ensure_dir()
    path = _path(farmer_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
