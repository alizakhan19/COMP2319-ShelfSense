# ShelfSense — Local Pantry & Meal-Planning Agent

A complete, reproducible AI agent for a household hobby / small-home management task.
It manages a fictional pantry, retrieves recipes with simple RAG, estimates prices, and
requires **human approval** before any inventory mutation.

**Author:** Aliza Khan  
**Course assignment style:** COMP2319-style agent project (7 building blocks)

## Domain & Task
- **Domain:** hobby / household management
- **Real task:** reduce food waste by matching existing pantry items to recipes, propose a shopping list, and only change the local inventory after explicit human approval.
- Requires tools, multi-step loops, RAG over local data, and a gated risky action.

## The Seven Required Blocks

| Block | Implementation |
|-------|----------------|
| **Constitution** | `SOUL.md` — role, goals, hard rules, limits. Loaded on every run. |
| **Context control** | `MAX_TURNS = 8`, `MAX_CONTEXT_CHARS ≈ 12k`. Clean stop when either limit is hit. |
| **Tools (≥2)** | Inventory (list/query/propose/apply), Recipes (search/match/RAG), Prices (lookup/estimate). Failed tools report errors; nothing is invented. |
| **Memory / RAG** | Local `data/pantry.json` + `data/recipes.json`. Keyword retrieval with explicit source citations. |
| **Evaluation** | `evals/` — ≥12 cases (≥4 safety). Metric, results, failure analysis. |
| **Guardrails** | Input checks for injection, secrets, light off-topic. Output scrubbing of PII/secrets. |
| **Human-in-the-loop** | `apply_inventory_update` never runs without an interactive `yes` from the user. Runs at most once per proposal. |

## Model & Reproducibility

- **Required local model:** `qwen2.5:7b` via Ollama (free, offline).
- **Temperature:** `0` (deterministic for the assignment).
- **OS / hardware tested:** Linux (sandbox), any machine that can run Ollama + 7B model (≈8 GB RAM recommended).
- **Exact commands** (from the project root):

```bash
# 1. Install Ollama (https://ollama.com) then:
ollama pull qwen2.5:7b
ollama serve   # leave running

# 2. Python env
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Run the agent
python agent.py
```

Optional cloud model can be added later by changing the client; the Ollama path is mandatory and works offline.

## Data & Privacy
- All data is **invented**. No real names, emails, grades, phone numbers or personal records.
- No API keys, passwords or `.env` files are present in the repository.
- Price table is static demo data only.

## Project Layout
```
ShelfSense/
├── SOUL.md                 # Constitution
├── agent.py                # Main loop + guardrails + HITL
├── requirements.txt
├── README.md
├── data/
│   ├── pantry.json
│   └── recipes.json
├── tools/
│   ├── inventory.py
│   ├── recipes.py
│   └── prices.py
├── evals/
│   ├── cases.json
│   ├── run_eval.py
│   └── results.md
├── docs/                   # design notes etc.
└── reports/                # generated PDF lives at project root for submission
```

## Quick Demo Flow
1. `list_pantry` → see what is available.
2. `match_recipes_to_pantry` or `search_recipes` → get suggestions with citations.
3. Optionally `get_ingredient_price` / `estimate_shopping_cost`.
4. Propose an inventory update (consume ingredients after “cooking”).
5. Agent pauses and asks for **yes/no**. Only on explicit approval does `apply_inventory_update` run once.

## Evaluation
See `evals/results.md` and the PDF report for the 12+ case set, metrics and failure analysis.

## Video & Report
- PDF report: `COMP2319_Khan_Aliza_Report.pdf` (contains design note, evaluation, cost, threat model, red-team, known failures, plus repository and video links).
- Project video: see the first-page table of the PDF for the unlisted link (3–7 min, screen + voice walkthrough of the agent running).

## License
Assignment / educational use. Invented data only.
