"""
farmer_store.py — CRUD for farmer profiles stored as JSON files.

Each farmer is a JSON file at  data/farmers/{farmer_id}.json
Farmer IDs are generated as short UUIDs (8 chars).
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

_DATA_DIR = os.path.join(os.path.dirname(__file__), "data", "farmers")


def _ensure_dir() -> None:
    os.makedirs(_DATA_DIR, exist_ok=True)


def _path(farmer_id: str) -> str:
    return os.path.join(_DATA_DIR, f"{farmer_id}.json")


# ── CREATE ───────────────────────────────────────────────────────────────────

def create_farmer(
    name: str,
    phone: str,
    location: str = "",
    land_acres: float = 0,
    crop: str = "",
    irrigation_mode: str = "",
    soil_type: str = "",
    sowing_date: str = "",
) -> dict[str, Any]:
    """
    Register a new farmer and persist to disk.

    Returns the full farmer dict including generated ``id``.
    """
    _ensure_dir()
    farmer_id = uuid.uuid4().hex[:8]
    farmer: dict[str, Any] = {
        "id": farmer_id,
        "name": name,
        "phone": phone,
        "location": location,
        "land_acres": land_acres,
        "crop": crop,
        "irrigation_mode": irrigation_mode,
        "soil_type": soil_type,
        "sowing_date": sowing_date,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _write(farmer_id, farmer)
    logger.info("Farmer created  id=%s  name=%s  phone=%s", farmer_id, name, phone)
    return farmer


# ── READ ─────────────────────────────────────────────────────────────────────

def get_farmer(farmer_id: str) -> dict[str, Any] | None:
    """Return a single farmer dict, or None if not found."""
    fp = _path(farmer_id)
    if not os.path.isfile(fp):
        return None
    try:
        with open(fp, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        logger.exception("Failed to read farmer %s", farmer_id)
        return None


def get_farmer_by_phone(phone: str) -> dict[str, Any] | None:
    """Look up a farmer by their phone number (linear scan)."""
    for f in list_farmers():
        if f.get("phone") == phone:
            return f
    return None


def list_farmers() -> list[dict[str, Any]]:
    """Return all farmer profiles, sorted by name."""
    _ensure_dir()
    farmers: list[dict[str, Any]] = []
    for fname in os.listdir(_DATA_DIR):
        if not fname.endswith(".json"):
            continue
        fp = os.path.join(_DATA_DIR, fname)
        try:
            with open(fp, "r", encoding="utf-8") as fh:
                farmers.append(json.load(fh))
        except (json.JSONDecodeError, OSError):
            logger.warning("Skipping corrupt farmer file %s", fname)
    farmers.sort(key=lambda f: f.get("name", ""))
    return farmers


# ── UPDATE ───────────────────────────────────────────────────────────────────

def update_farmer(farmer_id: str, **fields: Any) -> dict[str, Any] | None:
    """
    Merge *fields* into an existing farmer record. Returns updated dict
    or None if farmer not found.
    """
    farmer = get_farmer(farmer_id)
    if farmer is None:
        return None
    # Only allow known keys to be updated
    allowed = {
        "name", "phone", "location", "land_acres", "crop",
        "irrigation_mode", "soil_type", "sowing_date",
    }
    for k, v in fields.items():
        if k in allowed:
            farmer[k] = v
    farmer["updated_at"] = datetime.now(timezone.utc).isoformat()
    _write(farmer_id, farmer)
    logger.info("Farmer updated  id=%s  fields=%s", farmer_id, list(fields.keys()))
    return farmer


# ── DELETE ───────────────────────────────────────────────────────────────────

def delete_farmer(farmer_id: str) -> bool:
    """Remove a farmer file. Returns True if deleted, False if not found."""
    fp = _path(farmer_id)
    if os.path.isfile(fp):
        os.remove(fp)
        logger.info("Farmer deleted  id=%s", farmer_id)
        return True
    return False


# ── Internal ─────────────────────────────────────────────────────────────────

def _write(farmer_id: str, data: dict[str, Any]) -> None:
    fp = _path(farmer_id)
    with open(fp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
