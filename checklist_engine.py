"""
checklist_engine.py — Rule-based engine for generating and updating
dynamic farming checklists.

No LLM dependency.  Uses crop lifecycle calendars and agronomic rules
to produce actionable tasks for each farmer profile.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

logger = logging.getLogger(__name__)

# ── Crop lifecycle rules ─────────────────────────────────────────────────────
# Each crop maps to a list of task templates.
# "day_offset" is relative to sowing_date (0 = sowing day).
# If sowing_date is unknown we use generic recurring tasks instead.

CROP_TASKS: dict[str, list[dict[str, Any]]] = {
    "Rice": [
        {"task": "Prepare nursery bed and soak seeds", "category": "sowing", "day_offset": -7, "priority": "high"},
        {"task": "Transplant seedlings to main field", "category": "sowing", "day_offset": 0, "priority": "high"},
        {"task": "Apply basal dose of fertilizer (DAP + Potash)", "category": "fertilizer", "day_offset": 1, "priority": "high"},
        {"task": "Maintain 2-3 cm standing water in field", "category": "irrigation", "day_offset": 3, "priority": "high"},
        {"task": "First weeding — manual or herbicide", "category": "weeding", "day_offset": 20, "priority": "medium"},
        {"task": "Apply first top-dressing of Urea", "category": "fertilizer", "day_offset": 21, "priority": "high"},
        {"task": "Check for stem borer and leaf folder pests", "category": "pest", "day_offset": 30, "priority": "medium"},
        {"task": "Second weeding", "category": "weeding", "day_offset": 40, "priority": "medium"},
        {"task": "Apply second top-dressing of Urea", "category": "fertilizer", "day_offset": 45, "priority": "high"},
        {"task": "Monitor for blast disease", "category": "pest", "day_offset": 50, "priority": "medium"},
        {"task": "Drain field water before flowering", "category": "irrigation", "day_offset": 60, "priority": "high"},
        {"task": "Check panicle emergence and grain filling", "category": "harvest", "day_offset": 75, "priority": "medium"},
        {"task": "Stop irrigation 10 days before harvest", "category": "irrigation", "day_offset": 100, "priority": "high"},
        {"task": "Harvest when 80% grains turn golden", "category": "harvest", "day_offset": 110, "priority": "high"},
        {"task": "Dry harvested paddy to 14% moisture", "category": "harvest", "day_offset": 113, "priority": "high"},
    ],
    "Wheat": [
        {"task": "Plough field and apply FYM / compost", "category": "sowing", "day_offset": -10, "priority": "high"},
        {"task": "Sow wheat seeds at recommended spacing", "category": "sowing", "day_offset": 0, "priority": "high"},
        {"task": "Apply basal fertilizer (NPK)", "category": "fertilizer", "day_offset": 0, "priority": "high"},
        {"task": "First irrigation (Crown Root Initiation)", "category": "irrigation", "day_offset": 21, "priority": "high"},
        {"task": "Apply first top-dressing of Nitrogen", "category": "fertilizer", "day_offset": 21, "priority": "high"},
        {"task": "Weed control — manual or herbicide", "category": "weeding", "day_offset": 25, "priority": "medium"},
        {"task": "Second irrigation (Tillering stage)", "category": "irrigation", "day_offset": 42, "priority": "high"},
        {"task": "Monitor for aphids and termites", "category": "pest", "day_offset": 45, "priority": "medium"},
        {"task": "Third irrigation (Jointing stage)", "category": "irrigation", "day_offset": 60, "priority": "high"},
        {"task": "Check for rust and powdery mildew", "category": "pest", "day_offset": 65, "priority": "medium"},
        {"task": "Fourth irrigation (Flowering)", "category": "irrigation", "day_offset": 80, "priority": "high"},
        {"task": "Fifth irrigation (Grain filling)", "category": "irrigation", "day_offset": 100, "priority": "medium"},
        {"task": "Harvest when grains are hard and golden", "category": "harvest", "day_offset": 120, "priority": "high"},
        {"task": "Thresh and store at 12% moisture", "category": "harvest", "day_offset": 123, "priority": "high"},
    ],
    "Sugarcane": [
        {"task": "Prepare field with deep ploughing", "category": "sowing", "day_offset": -14, "priority": "high"},
        {"task": "Plant setts in furrows", "category": "sowing", "day_offset": 0, "priority": "high"},
        {"task": "Apply basal fertilizer + FYM", "category": "fertilizer", "day_offset": 1, "priority": "high"},
        {"task": "Light irrigation after planting", "category": "irrigation", "day_offset": 2, "priority": "high"},
        {"task": "Gap filling — replace dead setts", "category": "sowing", "day_offset": 30, "priority": "medium"},
        {"task": "First weeding and earthing up", "category": "weeding", "day_offset": 45, "priority": "medium"},
        {"task": "Apply Nitrogen top-dressing (1st)", "category": "fertilizer", "day_offset": 60, "priority": "high"},
        {"task": "Check for early shoot borer", "category": "pest", "day_offset": 45, "priority": "medium"},
        {"task": "Second earthing up", "category": "weeding", "day_offset": 90, "priority": "medium"},
        {"task": "Apply Nitrogen top-dressing (2nd)", "category": "fertilizer", "day_offset": 90, "priority": "high"},
        {"task": "Monitor for internode borer", "category": "pest", "day_offset": 120, "priority": "medium"},
        {"task": "Trash mulching to conserve moisture", "category": "irrigation", "day_offset": 150, "priority": "medium"},
        {"task": "Check for red rot disease", "category": "pest", "day_offset": 180, "priority": "medium"},
        {"task": "Stop irrigation 15 days before harvest", "category": "irrigation", "day_offset": 330, "priority": "high"},
        {"task": "Harvest sugarcane", "category": "harvest", "day_offset": 345, "priority": "high"},
    ],
    "Cotton": [
        {"task": "Deep plough and level the field", "category": "sowing", "day_offset": -10, "priority": "high"},
        {"task": "Sow treated cotton seeds", "category": "sowing", "day_offset": 0, "priority": "high"},
        {"task": "Apply basal fertilizer (NPK)", "category": "fertilizer", "day_offset": 0, "priority": "high"},
        {"task": "First irrigation after sowing", "category": "irrigation", "day_offset": 3, "priority": "high"},
        {"task": "Thinning — maintain plant spacing", "category": "weeding", "day_offset": 20, "priority": "medium"},
        {"task": "First weeding", "category": "weeding", "day_offset": 25, "priority": "medium"},
        {"task": "Apply Nitrogen top-dressing", "category": "fertilizer", "day_offset": 30, "priority": "high"},
        {"task": "Check for bollworm — install pheromone traps", "category": "pest", "day_offset": 40, "priority": "high"},
        {"task": "Monitor for aphids and jassids", "category": "pest", "day_offset": 50, "priority": "medium"},
        {"task": "Second top-dressing of fertilizer", "category": "fertilizer", "day_offset": 60, "priority": "high"},
        {"task": "Check for leaf spot and wilt diseases", "category": "pest", "day_offset": 70, "priority": "medium"},
        {"task": "Irrigate during boll formation", "category": "irrigation", "day_offset": 80, "priority": "high"},
        {"task": "First picking when bolls open fully", "category": "harvest", "day_offset": 120, "priority": "high"},
        {"task": "Second picking", "category": "harvest", "day_offset": 140, "priority": "high"},
        {"task": "Third picking and crop residue removal", "category": "harvest", "day_offset": 160, "priority": "medium"},
    ],
    "Vegetables": [
        {"task": "Prepare raised beds / ridges", "category": "sowing", "day_offset": -5, "priority": "high"},
        {"task": "Sow seeds or transplant seedlings", "category": "sowing", "day_offset": 0, "priority": "high"},
        {"task": "Apply organic manure + basal fertilizer", "category": "fertilizer", "day_offset": 0, "priority": "high"},
        {"task": "Irrigate immediately after transplanting", "category": "irrigation", "day_offset": 0, "priority": "high"},
        {"task": "Mulch to conserve moisture", "category": "irrigation", "day_offset": 5, "priority": "medium"},
        {"task": "First weeding", "category": "weeding", "day_offset": 15, "priority": "medium"},
        {"task": "Apply foliar spray (micronutrients)", "category": "fertilizer", "day_offset": 20, "priority": "medium"},
        {"task": "Check for caterpillars and sucking pests", "category": "pest", "day_offset": 20, "priority": "medium"},
        {"task": "Top-dress with Nitrogen", "category": "fertilizer", "day_offset": 30, "priority": "high"},
        {"task": "Check for fungal diseases (blight / mildew)", "category": "pest", "day_offset": 35, "priority": "medium"},
        {"task": "Irrigate regularly during fruiting", "category": "irrigation", "day_offset": 40, "priority": "high"},
        {"task": "Harvest mature produce", "category": "harvest", "day_offset": 50, "priority": "high"},
        {"task": "Continue picking at 3-day intervals", "category": "harvest", "day_offset": 53, "priority": "medium"},
        {"task": "Post-harvest soil amendment", "category": "fertilizer", "day_offset": 70, "priority": "low"},
    ],
}

# Generic tasks when crop is unknown or sowing date is missing
GENERIC_TASKS: list[dict[str, Any]] = [
    {"task": "Check soil moisture level", "category": "irrigation", "priority": "high"},
    {"task": "Inspect crop for pest or disease signs", "category": "pest", "priority": "medium"},
    {"task": "Verify fertilizer schedule is on track", "category": "fertilizer", "priority": "medium"},
    {"task": "Clear weeds around crop rows", "category": "weeding", "priority": "medium"},
    {"task": "Check irrigation system for leaks / blockages", "category": "irrigation", "priority": "medium"},
    {"task": "Monitor weather forecast for next 3 days", "category": "general", "priority": "low"},
    {"task": "Ensure pesticide stock is adequate", "category": "pest", "priority": "low"},
    {"task": "Plan next irrigation schedule", "category": "irrigation", "priority": "medium"},
    {"task": "Check crop growth stage and document", "category": "general", "priority": "low"},
    {"task": "Review market prices for your crop", "category": "harvest", "priority": "low"},
]

# Extra tasks based on irrigation mode
IRRIGATION_EXTRAS: dict[str, list[dict[str, Any]]] = {
    "Drip": [
        {"task": "Clean drip emitters and filters", "category": "irrigation", "priority": "medium"},
        {"task": "Check drip line pressure and flow rate", "category": "irrigation", "priority": "medium"},
    ],
    "Sprinkler": [
        {"task": "Check sprinkler heads for clogging", "category": "irrigation", "priority": "medium"},
        {"task": "Adjust sprinkler timing for current weather", "category": "irrigation", "priority": "low"},
    ],
    "Flood": [
        {"task": "Level field bunds to prevent water loss", "category": "irrigation", "priority": "medium"},
    ],
    "Rainfed": [
        {"task": "Check rainwater harvesting structures", "category": "irrigation", "priority": "high"},
        {"task": "Apply mulch to retain soil moisture", "category": "irrigation", "priority": "high"},
    ],
}


# ── Public API ───────────────────────────────────────────────────────────────

def generate_initial_checklist(farmer: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Produce a list of checklist items based on the farmer's profile.

    Each item is a dict::

        {
            "id": "ck_001",
            "task": "...",
            "category": "irrigation" | "fertilizer" | "pest" | …,
            "status": "pending",
            "due_date": "2026-02-20" | None,
            "priority": "high" | "medium" | "low",
            "notes": "",
            "source": "initial",
        }
    """
    crop = farmer.get("crop", "").strip()
    sowing_raw = farmer.get("sowing_date", "").strip()
    irrigation = farmer.get("irrigation_mode", "").strip()

    sowing_date = _parse_date(sowing_raw)
    items: list[dict[str, Any]] = []

    # 1. Crop-specific lifecycle tasks
    templates = CROP_TASKS.get(crop, [])
    if templates and sowing_date:
        today = datetime.now(timezone.utc).date()
        for t in templates:
            due = (sowing_date + timedelta(days=t["day_offset"])).date()
            # Only include tasks that are still relevant (due today or in the future,
            # or up to 7 days in the past so the farmer can still catch up)
            if due >= today - timedelta(days=7):
                items.append(_make_item(t, due_date=due.isoformat()))
    elif templates:
        # No sowing date — include all tasks without due dates
        for t in templates:
            items.append(_make_item(t, due_date=None))
    else:
        # Unknown crop — use generic tasks
        for t in GENERIC_TASKS:
            items.append(_make_item(t, due_date=None))

    # 2. Irrigation-mode specific extras
    extras = IRRIGATION_EXTRAS.get(irrigation, [])
    for t in extras:
        items.append(_make_item(t, due_date=None))

    # 3. Always add a few universal tasks
    universal = [
        {"task": "Monitor weather forecast for this week", "category": "general", "priority": "low"},
        {"task": "Check market prices for your crop", "category": "harvest", "priority": "low"},
    ]
    for t in universal:
        items.append(_make_item(t, due_date=None))

    # Assign sequential IDs
    for i, item in enumerate(items, start=1):
        item["id"] = f"ck_{i:03d}"

    logger.info(
        "Generated %d checklist items for farmer %s (crop=%s)",
        len(items), farmer.get("id"), crop,
    )
    return items


def update_checklist_from_responses(
    checklist_items: list[dict[str, Any]],
    call_responses: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Update checklist items based on the farmer's call responses.

    Parameters
    ----------
    checklist_items : list
        Current checklist items.
    call_responses : list
        List of ``{"question": …, "answer": …, "checklist_item_id": …}`` dicts
        from the latest call.

    Returns
    -------
    (updated_items, change_log)
        The modified items list and a human-readable list of changes made.
    """
    changes: list[str] = []

    for resp in call_responses:
        item_id = resp.get("checklist_item_id")
        answer = resp.get("answer", "").lower()

        if not item_id:
            continue

        item = _find_item(checklist_items, item_id)
        if item is None:
            continue

        # Map standard answers to status changes
        if answer in ("yes", "done", "completed"):
            if item["status"] != "done":
                item["status"] = "done"
                item["notes"] = f"Completed (reported via call)"
                changes.append(f"✓ Marked DONE: {item['task']}")

        elif answer in ("no", "not done", "not yet"):
            if item["status"] != "at_risk":
                item["status"] = "at_risk"
                item["priority"] = "high"
                item["notes"] = "Farmer reported NOT done — needs attention"
                changes.append(f"⚠ Flagged AT RISK: {item['task']}")

        elif answer in ("partially", "partial", "in progress"):
            item["status"] = "in_progress"
            item["notes"] = "Farmer reported partially done"
            changes.append(f"◐ In progress: {item['task']}")

        elif answer in ("skipped", "not applicable", "n/a"):
            item["status"] = "skipped"
            item["notes"] = "Farmer says not applicable"
            changes.append(f"⊘ Skipped: {item['task']}")

    # If many items are "at_risk", add an urgent follow-up item
    at_risk_count = sum(1 for i in checklist_items if i.get("status") == "at_risk")
    if at_risk_count >= 3:
        follow_up = _make_item(
            {"task": "URGENT: Multiple tasks overdue — schedule field visit",
             "category": "general", "priority": "high"},
            due_date=datetime.now(timezone.utc).date().isoformat(),
        )
        max_id = max((int(i["id"].split("_")[1]) for i in checklist_items if i["id"].startswith("ck_")), default=0)
        follow_up["id"] = f"ck_{max_id + 1:03d}"
        follow_up["source"] = "call_update"
        checklist_items.append(follow_up)
        changes.append("🚨 Added URGENT follow-up task due to multiple at-risk items")

    logger.info("Checklist updated: %d changes", len(changes))
    return checklist_items, changes


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_item(template: dict[str, Any], due_date: str | None) -> dict[str, Any]:
    return {
        "id": "",  # assigned later
        "task": template["task"],
        "category": template.get("category", "general"),
        "status": "pending",
        "due_date": due_date,
        "priority": template.get("priority", "medium"),
        "notes": "",
        "source": "initial",
    }


def _find_item(items: list[dict[str, Any]], item_id: str) -> dict[str, Any] | None:
    for item in items:
        if item.get("id") == item_id:
            return item
    return None


def _parse_date(s: str) -> datetime | None:
    """Try a few common date formats."""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None
