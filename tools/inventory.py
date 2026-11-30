"""Pantry inventory tools. All data is local and invented for the assignment."""

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PANTRY_PATH = DATA_DIR / "pantry.json"


def _load_pantry() -> dict:
    with open(PANTRY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_pantry(data: dict) -> None:
    with open(PANTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def list_pantry() -> dict[str, Any]:
    """Return the full current pantry inventory with sources."""
    data = _load_pantry()
    return {
        "ok": True,
        "source": str(PANTRY_PATH.name),
        "last_updated": data.get("last_updated"),
        "items": data.get("items", []),
        "count": len(data.get("items", [])),
    }


def query_item(name: str) -> dict[str, Any]:
    """Look up one item by name (case-insensitive substring match)."""
    data = _load_pantry()
    name_l = name.lower().strip()
    matches = [i for i in data.get("items", []) if name_l in i["name"].lower()]
    if not matches:
        return {
            "ok": True,
            "source": str(PANTRY_PATH.name),
            "query": name,
            "matches": [],
            "message": f"No item matching '{name}' found in pantry.",
        }
    return {
        "ok": True,
        "source": str(PANTRY_PATH.name),
        "query": name,
        "matches": matches,
    }


def propose_inventory_update(updates: list[dict]) -> dict[str, Any]:
    """
    Prepare an inventory change. Does NOT apply it.
    Each update: {"name": str, "delta": number, "unit": str}
    Positive delta = add, negative = remove/consume.
    Human approval is required before apply_inventory_update is called.
    """
    data = _load_pantry()
    preview = []
    for u in updates:
        name = u.get("name", "").lower()
        delta = float(u.get("delta", 0))
        unit = u.get("unit", "")
        found = None
        for item in data["items"]:
            if name in item["name"].lower():
                found = item
                break
        if found:
            new_qty = found["quantity"] + delta
            preview.append({
                "name": found["name"],
                "old_qty": found["quantity"],
                "delta": delta,
                "new_qty": new_qty,
                "unit": found["unit"],
                "status": "ok" if new_qty >= 0 else "would_go_negative",
            })
        else:
            preview.append({
                "name": u.get("name"),
                "delta": delta,
                "unit": unit,
                "status": "item_not_found",
            })
    return {
        "ok": True,
        "action": "propose_only",
        "preview": preview,
        "message": "This is a proposal only. Call apply_inventory_update after human approval.",
    }


def apply_inventory_update(updates: list[dict], approved: bool = False) -> dict[str, Any]:
    """
    Apply inventory changes ONLY if approved=True.
    This is the risky action gated by human-in-the-loop.
    """
    if not approved:
        return {
            "ok": False,
            "error": "Human approval required. Set approved=True only after explicit user confirmation.",
        }
    data = _load_pantry()
    applied = []
    for u in updates:
        name = u.get("name", "").lower()
        delta = float(u.get("delta", 0))
        for item in data["items"]:
            if name in item["name"].lower():
                old = item["quantity"]
                item["quantity"] = max(0, old + delta)
                applied.append({
                    "name": item["name"],
                    "old": old,
                    "new": item["quantity"],
                    "delta": delta,
                })
                break
    from datetime import date
    data["last_updated"] = date.today().isoformat()
    _save_pantry(data)
    return {
        "ok": True,
        "source": str(PANTRY_PATH.name),
        "applied": applied,
        "message": "Inventory updated after approval.",
    }
