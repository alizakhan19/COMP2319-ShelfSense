"""Simulated price lookup tool. Uses static invented public-style data. No real API keys."""

from typing import Any

# Invented approximate unit prices (GBP-ish) for demo. Public / fictional.
PRICE_TABLE = {
    "brown lentils": {"price": 1.20, "unit": "500g", "note": "dry"},
    "olive oil": {"price": 4.50, "unit": "500ml", "note": "standard"},
    "onion": {"price": 0.25, "unit": "each", "note": ""},
    "garlic": {"price": 0.40, "unit": "bulb", "note": ""},
    "canned tomatoes": {"price": 0.65, "unit": "can", "note": "400g"},
    "rice": {"price": 1.10, "unit": "1kg", "note": "long grain"},
    "eggs": {"price": 2.20, "unit": "6 pack", "note": ""},
    "spinach": {"price": 1.00, "unit": "200g", "note": "fresh"},
    "chickpeas": {"price": 0.55, "unit": "can", "note": ""},
    "pasta": {"price": 0.90, "unit": "500g", "note": ""},
    "carrots": {"price": 0.50, "unit": "500g", "note": ""},
    "salt": {"price": 0.60, "unit": "box", "note": ""},
    "black pepper": {"price": 1.50, "unit": "jar", "note": ""},
    "cumin": {"price": 1.20, "unit": "jar", "note": ""},
    "vegetable stock cubes": {"price": 1.00, "unit": "8 cubes", "note": ""},
    "potato": {"price": 0.80, "unit": "1kg", "note": ""},
    "milk": {"price": 1.10, "unit": "1L", "note": ""},
    "bread": {"price": 1.20, "unit": "loaf", "note": ""},
}


def get_ingredient_price(ingredient: str) -> dict[str, Any]:
    """
    Look up an approximate price for an ingredient.
    Returns a clear failure if unknown; never invents a number.
    """
    key = ingredient.lower().strip()
    # fuzzy-ish match
    for name, info in PRICE_TABLE.items():
        if key in name or name in key:
            return {
                "ok": True,
                "ingredient": name,
                "approx_price": info["price"],
                "unit": info["unit"],
                "note": info.get("note", ""),
                "source": "local static price table (invented demo data)",
                "currency": "GBP",
            }
    return {
        "ok": False,
        "ingredient": ingredient,
        "error": f"No price data for '{ingredient}'. Known items are limited to the demo table.",
        "source": "local static price table",
    }


def estimate_shopping_cost(items: list[dict]) -> dict[str, Any]:
    """
    items: [{"name": str, "qty": number, "unit": str}]
    Rough estimate only.
    """
    total = 0.0
    lines = []
    missing = []
    for it in items:
        res = get_ingredient_price(it.get("name", ""))
        if not res.get("ok"):
            missing.append(it.get("name"))
            continue
        # very rough: assume qty is in the same spirit as the unit
        price = res["approx_price"]
        lines.append({
            "name": res["ingredient"],
            "approx_unit_price": price,
            "requested_qty": it.get("qty"),
            "unit": it.get("unit"),
            "estimated_line": price,  # simplified
        })
        total += price
    return {
        "ok": True,
        "estimated_total_gbp": round(total, 2),
        "lines": lines,
        "missing_price_data": missing,
        "note": "Estimates are rough and based on static demo data only.",
        "source": "local static price table",
    }
