"""Recipe RAG / retrieval tools. Local data only."""

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RECIPES_PATH = DATA_DIR / "recipes.json"


def _load_recipes() -> list[dict]:
    with open(RECIPES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def search_recipes(query: str = "", max_results: int = 5) -> dict[str, Any]:
    """
    Simple keyword RAG over local recipes.
    Matches title, tags, and ingredient names.
    Always cites the recipe id and source file.
    """
    recipes = _load_recipes()
    q = query.lower().strip()
    if not q:
        # return a few popular ones
        selected = recipes[:max_results]
        return {
            "ok": True,
            "source": RECIPES_PATH.name,
            "query": query or "(all)",
            "results": selected,
            "count": len(selected),
        }

    scored = []
    for r in recipes:
        score = 0
        text = (r["title"] + " " + " ".join(r.get("tags", [])) + " " +
                " ".join(i["name"] for i in r["ingredients"])).lower()
        for term in q.split():
            if term in text:
                score += 1
        if score > 0:
            scored.append((score, r))
    scored.sort(key=lambda x: -x[0])
    results = [r for _, r in scored[:max_results]]
    return {
        "ok": True,
        "source": RECIPES_PATH.name,
        "query": query,
        "results": results,
        "count": len(results),
        "citation_note": "All recipes come from the local recipes.json file shipped with the agent.",
    }


def get_recipe_by_id(recipe_id: str) -> dict[str, Any]:
    recipes = _load_recipes()
    for r in recipes:
        if r["id"].lower() == recipe_id.lower():
            return {
                "ok": True,
                "source": RECIPES_PATH.name,
                "recipe": r,
            }
    return {
        "ok": False,
        "source": RECIPES_PATH.name,
        "error": f"Recipe id '{recipe_id}' not found.",
    }


def match_recipes_to_pantry(pantry_names: list[str], max_results: int = 5) -> dict[str, Any]:
    """
    Score recipes by how many of their ingredients appear in the given pantry name list.
    Useful after a list_pantry call.
    """
    recipes = _load_recipes()
    pantry_set = {n.lower() for n in pantry_names}
    scored = []
    for r in recipes:
        ingredients = [i["name"].lower() for i in r["ingredients"]]
        matches = sum(1 for ing in ingredients if any(p in ing or ing in p for p in pantry_set))
        coverage = matches / max(len(ingredients), 1)
        scored.append((coverage, matches, r))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    results = []
    for cov, m, r in scored[:max_results]:
        results.append({
            "recipe": r,
            "matched_ingredients": m,
            "coverage": round(cov, 2),
        })
    return {
        "ok": True,
        "source": RECIPES_PATH.name,
        "results": results,
        "count": len(results),
    }
