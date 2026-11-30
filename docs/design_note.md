# Design Note — ShelfSense

## Problem
Households often buy food that is already present or that does not match what they will actually cook, leading to waste. A lightweight local agent can surface existing inventory, match it to a small recipe collection, and only propose changes after human review.

## Architecture
- **Constitution:** `SOUL.md` injected as the system message on every run.
- **Context control:** hard `MAX_TURNS=8` and character budget; older turns truncated.
- **Tools:** pure-Python functions with explicit JSON results; failures are returned as data, never fabricated by the model.
- **RAG:** keyword scoring over `recipes.json` + direct inventory queries. Source file name is always returned so the model can cite it.
- **Guardrails:** regex input filters + output scrubbing before display.
- **HITL:** `apply_inventory_update` is unreachable without an interactive yes; the agent surfaces a preview first.

## Why local Ollama + qwen2.5:7b
- Fully offline after the model is pulled.
- Temperature 0 for reproducible assignment runs.
- 7B fits common student hardware while still supporting tool-calling style prompts.

## Loop example
User asks for a meal → list_pantry → match_recipes_to_pantry → (optional price check) → propose consume ingredients → human yes/no → apply once.

## Risks addressed
- Silent mutation of state → gated.
- Hallucinated inventory → forced tool use + citation rule.
- Prompt injection → constitution + input filter.
