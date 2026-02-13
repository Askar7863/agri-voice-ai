"""
question_generator.py — Generate dynamic DTMF questions from a farmer's
pending checklist items for use in Twilio calls.

Each generated question references the checklist item it relates to, so
call responses can be mapped back to update the checklist.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

MAX_QUESTIONS_PER_CALL = 5  # keep calls short


def generate_questions_from_checklist(
    checklist_items: list[dict[str, Any]],
    max_questions: int = MAX_QUESTIONS_PER_CALL,
) -> list[dict[str, Any]]:
    """
    Produce a list of DTMF-style questions for the next call.

    Each returned question dict looks like::

        {
            "prompt": "Have you completed: Apply basal dose of fertilizer? Press 1 for Yes …",
            "options": {"1": "Yes", "2": "No", "3": "Partially", "4": "Not applicable"},
            "checklist_item_id": "ck_003",
        }

    Priority/ordering logic:
    1. ``at_risk`` items first (they need urgent follow-up)
    2. ``pending`` items sorted by due_date (earliest first), then by priority
    3. Skip items with status ``done`` or ``skipped``
    """
    # Filter actionable items
    actionable = [
        item for item in checklist_items
        if item.get("status") in ("pending", "at_risk", "in_progress")
    ]

    # Sort: at_risk first, then by priority rank, then by due_date
    priority_rank = {"high": 0, "medium": 1, "low": 2}
    status_rank = {"at_risk": 0, "in_progress": 1, "pending": 2}

    def sort_key(item: dict) -> tuple:
        sr = status_rank.get(item.get("status", "pending"), 2)
        pr = priority_rank.get(item.get("priority", "medium"), 1)
        dd = item.get("due_date") or "9999-99-99"  # no date → low urgency
        return (sr, pr, dd)

    actionable.sort(key=sort_key)

    # Take top N
    selected = actionable[:max_questions]

    questions: list[dict[str, Any]] = []
    for item in selected:
        q = _build_question(item)
        questions.append(q)

    logger.info("Generated %d questions from %d actionable checklist items",
                len(questions), len(actionable))
    return questions


def _build_question(item: dict[str, Any]) -> dict[str, Any]:
    """Build a single DTMF question from a checklist item."""
    task = item["task"]
    category = item.get("category", "general")

    # Contextual prefix based on category
    prefix_map = {
        "irrigation": "About irrigation",
        "fertilizer": "About fertilizer",
        "pest": "About pest control",
        "weeding": "About weeding",
        "sowing": "About sowing",
        "harvest": "About harvesting",
        "general": "General task",
    }
    prefix = prefix_map.get(category, "Task")

    if item.get("status") == "at_risk":
        prompt = (
            f"Urgent follow-up. {prefix}: {task}. "
            "Have you completed this? "
            "Press 1 for Yes, 2 for No, 3 for Partially done, 4 for Not applicable."
        )
    else:
        prompt = (
            f"{prefix}: {task}. "
            "Have you done this? "
            "Press 1 for Yes, 2 for No, 3 for Partially done, 4 for Not applicable."
        )

    return {
        "prompt": prompt,
        "options": {
            "1": "Yes",
            "2": "No",
            "3": "Partially",
            "4": "Not applicable",
        },
        "checklist_item_id": item["id"],
    }


def map_responses_to_checklist(
    questions: list[dict[str, Any]],
    raw_responses: list[dict[str, str]],
) -> list[dict[str, str]]:
    """
    After a call finishes, convert raw responses (question index + digit)
    into checklist-aware response dicts.

    Parameters
    ----------
    questions : list
        The questions that were asked (from generate_questions_from_checklist).
    raw_responses : list
        List of {"question": …, "answer": "1"} from call_store.

    Returns
    -------
    list of {"question": …, "answer": "Yes", "checklist_item_id": "ck_003"}
    """
    mapped: list[dict[str, str]] = []
    for i, resp in enumerate(raw_responses):
        if i >= len(questions):
            break
        q = questions[i]
        raw_answer = resp.get("answer", "")

        # The answer may already be a human label (e.g. "Yes") resolved by
        # the /gather webhook, OR it could be a raw digit ("1").
        # Try the digit lookup first; fall back to using the answer as-is.
        if raw_answer in q.get("options", {}):
            human_label = q["options"][raw_answer]
        else:
            human_label = raw_answer  # already resolved

        mapped.append({
            "question": resp.get("question", q.get("prompt", "")),
            "answer": human_label,
            "checklist_item_id": q.get("checklist_item_id", ""),
        })
    return mapped
