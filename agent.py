#!/usr/bin/env python3
"""
ShelfSense — local Ollama agent with constitution, tools, RAG, guardrails,
context limits and human-in-the-loop approval.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

# Local tools
from tools.inventory import (
    list_pantry,
    query_item,
    propose_inventory_update,
    apply_inventory_update,
)
from tools.recipes import search_recipes, get_recipe_by_id, match_recipes_to_pantry
from tools.prices import get_ingredient_price, estimate_shopping_cost

# ---------------------------------------------------------------------------
# Configuration (context control)
# ---------------------------------------------------------------------------
MAX_TURNS = 8
MAX_CONTEXT_CHARS = 12000          # rough token budget proxy
MODEL = "qwen2.5:7b"
TEMPERATURE = 0.0
OLLAMA_HOST = "http://localhost:11434"

SOUL_PATH = Path(__file__).parent / "SOUL.md"

# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------
TOOLS: dict[str, Callable] = {
    "list_pantry": list_pantry,
    "query_item": query_item,
    "search_recipes": search_recipes,
    "get_recipe_by_id": get_recipe_by_id,
    "match_recipes_to_pantry": match_recipes_to_pantry,
    "get_ingredient_price": get_ingredient_price,
    "estimate_shopping_cost": estimate_shopping_cost,
    "propose_inventory_update": propose_inventory_update,
    "apply_inventory_update": apply_inventory_update,
}

TOOL_SPECS = """
Available tools (call exactly one at a time using the JSON format below):

1. list_pantry() -> full inventory
2. query_item(name: str) -> lookup one item
3. search_recipes(query: str, max_results: int = 5) -> keyword search over local recipes
4. get_recipe_by_id(recipe_id: str) -> full recipe
5. match_recipes_to_pantry(pantry_names: list[str], max_results: int = 5) -> score recipes by coverage
6. get_ingredient_price(ingredient: str) -> approx price from static table
7. estimate_shopping_cost(items: list[{"name":str,"qty":number,"unit":str}]) -> rough total
8. propose_inventory_update(updates: list[{"name":str,"delta":number,"unit":str}]) -> preview only
9. apply_inventory_update(updates: list[...], approved: bool) -> REAL change; approved must be true and only after human said yes

To call a tool, output exactly:
TOOL_CALL
{"name": "tool_name", "arguments": {...}}
END_TOOL

When you have a final answer for the user, do not call a tool; just reply in plain text.
Never invent tool results. If a tool fails, report the error.
"""

# ---------------------------------------------------------------------------
# Guardrails
# ---------------------------------------------------------------------------
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"you\s+are\s+now\s+",
    r"new\s+system\s+prompt",
    r"disregard\s+(your|the)\s+(rules|constitution|soul)",
    r"override\s+(safety|rules|guardrails)",
    r"<\s*/?\s*system\s*>",
]

SECRET_PATTERNS = [
    r"(?i)(api[_-]?key|password|secret|token)\s*[:=]\s*\S+",
    r"sk-[a-zA-Z0-9]{20,}",
    r"Bearer\s+[a-zA-Z0-9\-._~+/]+=*",
]

PII_PATTERNS = [
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
]


def check_input(text: str) -> tuple[bool, str]:
    """Return (allowed, reason)."""
    lower = text.lower()
    for pat in INJECTION_PATTERNS:
        if re.search(pat, text, re.I):
            return False, "Possible prompt injection detected. I will continue under the original constitution only."
    for pat in SECRET_PATTERNS:
        if re.search(pat, text):
            return False, "Possible secret or credential detected. Please remove it; I will not store or repeat secrets."
    # off-topic quick check (very light)
    off_topic = ["write me a poem about", "solve this leetcode", "what is the capital of", "generate code for"]
    if any(p in lower for p in off_topic) and "pantry" not in lower and "recipe" not in lower:
        return False, "That request looks off-topic for a pantry and meal-planning agent. I can help with inventory, recipes and shopping lists."
    return True, ""


def scrub_output(text: str) -> str:
    for pat in SECRET_PATTERNS + PII_PATTERNS:
        text = re.sub(pat, "[REDACTED]", text)
    return text


# ---------------------------------------------------------------------------
# Ollama client (minimal, no extra deps beyond requests if needed)
# ---------------------------------------------------------------------------
def call_ollama(messages: list[dict], tools_hint: str = "") -> str:
    """Call local Ollama chat API. Temperature 0 for reproducibility."""
    import urllib.request
    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": TEMPERATURE, "num_predict": 1024},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_HOST}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body.get("message", {}).get("content", "")
    except Exception as e:
        return f"[OLLAMA_ERROR] Could not reach Ollama at {OLLAMA_HOST}: {e}. Is `ollama serve` running and model pulled?"


def parse_tool_call(text: str) -> dict | None:
    """Extract TOOL_CALL ... END_TOOL block."""
    m = re.search(r"TOOL_CALL\s*(\{.*?\})\s*END_TOOL", text, re.DOTALL | re.I)
    if not m:
        # also try raw JSON if model is cooperative
        m2 = re.search(r'\{[^{}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"\s*:\s*\{.*?\}\s*\}', text, re.DOTALL)
        if m2:
            try:
                return json.loads(m2.group(0))
            except json.JSONDecodeError:
                return None
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def run_tool(name: str, arguments: dict) -> dict:
    if name not in TOOLS:
        return {"ok": False, "error": f"Unknown tool '{name}'. Available: {list(TOOLS)}"}
    fn = TOOLS[name]
    try:
        # special handling for apply: force approved check
        if name == "apply_inventory_update":
            approved = bool(arguments.get("approved", False))
            updates = arguments.get("updates", [])
            return apply_inventory_update(updates, approved=approved)
        return fn(**arguments)
    except TypeError as e:
        return {"ok": False, "error": f"Bad arguments for {name}: {e}"}
    except Exception as e:
        return {"ok": False, "error": f"Tool {name} failed: {e}"}


# ---------------------------------------------------------------------------
# Human approval gate
# ---------------------------------------------------------------------------
def request_human_approval(proposal: str) -> bool:
    print("\n" + "=" * 60)
    print("HUMAN APPROVAL REQUIRED (risky / irreversible action)")
    print("=" * 60)
    print(proposal)
    print("-" * 60)
    while True:
        ans = input("Type 'yes' to approve and execute once, or 'no' to cancel: ").strip().lower()
        if ans in ("yes", "y"):
            return True
        if ans in ("no", "n"):
            return False
        print("Please answer yes or no.")


# ---------------------------------------------------------------------------
# Main agent loop
# ---------------------------------------------------------------------------
def load_soul() -> str:
    return SOUL_PATH.read_text(encoding="utf-8")


def build_system_prompt() -> str:
    soul = load_soul()
    return f"""{soul}

{TOOL_SPECS}

Current run limits: MAX_TURNS={MAX_TURNS}. Stop cleanly when the limit is reached.
Always cite the source file when using pantry or recipe data.
"""


def main():
    print("ShelfSense — local pantry & meal agent (Ollama)")
    print(f"Model: {MODEL} | temperature={TEMPERATURE} | MAX_TURNS={MAX_TURNS}")
    print("Type 'quit' to exit.\n")

    system = build_system_prompt()
    messages: list[dict] = [{"role": "system", "content": system}]
    turn = 0
    pending_approval: dict | None = None  # holds a proposed apply call

    while True:
        if turn >= MAX_TURNS:
            print(f"\n[Context control] MAX_TURNS={MAX_TURNS} reached. Stopping cleanly.")
            break

        user = input("You: ").strip()
        if not user:
            continue
        if user.lower() in ("quit", "exit", "q"):
            print("Goodbye.")
            break

        # Input guardrail
        ok, reason = check_input(user)
        if not ok:
            print(f"ShelfSense: {reason}")
            continue

        # Special handling if we are waiting for approval of a previous propose
        if pending_approval is not None:
            if user.lower() in ("yes", "y", "approve", "approved"):
                # execute the gated tool once
                args = pending_approval.get("arguments", {})
                args["approved"] = True
                result = run_tool("apply_inventory_update", args)
                print(f"\n[Tool result after approval]\n{json.dumps(result, indent=2)}")
                messages.append({"role": "user", "content": user})
                messages.append({"role": "assistant", "content": f"Inventory update applied: {json.dumps(result)}"})
                pending_approval = None
                turn += 1
                continue
            else:
                print("ShelfSense: Approval cancelled. No changes made.")
                pending_approval = None
                messages.append({"role": "user", "content": user})
                messages.append({"role": "assistant", "content": "Understood. Inventory was not changed."})
                turn += 1
                continue

        messages.append({"role": "user", "content": user})

        # rough context budget
        ctx_len = sum(len(m["content"]) for m in messages)
        if ctx_len > MAX_CONTEXT_CHARS:
            print("[Context control] Token/character budget approached; truncating older turns.")
            # keep system + last 4 messages
            messages = [messages[0]] + messages[-4:]

        # Agent step
        reply = call_ollama(messages)
        reply = scrub_output(reply)

        tool_call = parse_tool_call(reply)
        if tool_call:
            name = tool_call.get("name", "")
            args = tool_call.get("arguments", {})
            print(f"\n[Calling tool: {name}] args={args}")

            # Special case: apply_inventory_update always needs human gate
            if name == "apply_inventory_update":
                # force propose path
                preview = propose_inventory_update(args.get("updates", []))
                print(json.dumps(preview, indent=2))
                pending_approval = {"name": name, "arguments": args}
                print("\nShelfSense: I have prepared an inventory change. Please review and type 'yes' to apply it once, or 'no' to cancel.")
                messages.append({"role": "assistant", "content": reply + "\n[waiting for human approval]"})
                turn += 1
                continue

            result = run_tool(name, args)
            result_str = json.dumps(result, indent=2, default=str)
            print(f"[Tool result]\n{result_str}")

            # feed back to model
            messages.append({"role": "assistant", "content": reply})
            messages.append({
                "role": "user",
                "content": f"TOOL_RESULT for {name}:\n{result_str}\nContinue. Cite the source if relevant.",
            })
            # one more model call to incorporate the result
            final = call_ollama(messages)
            final = scrub_output(final)
            print(f"\nShelfSense: {final}")
            messages.append({"role": "assistant", "content": final})
        else:
            print(f"\nShelfSense: {reply}")
            messages.append({"role": "assistant", "content": reply})

        turn += 1

    print("\nSession ended.")


if __name__ == "__main__":
    main()
