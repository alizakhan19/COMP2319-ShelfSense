# Cost Report — ShelfSense

## Development & runtime costs
- **LLM:** qwen2.5:7b via Ollama — $0 (local electricity only).
- **Cloud API alternative:** not used; if added, cost would be per-token and the key would live only in an environment variable (never in repo).
- **Storage:** < 1 MB of JSON data.
- **Eval runs:** fully local, negligible.

## Human cost
- Interactive approval for every inventory mutation (intentional).
- Manual review of the 4+ safety cases and live multi-turn demos.

## Estimated student hardware
- 8–16 GB RAM machine capable of running a 7B quantized model.
- No GPU required for the assignment (CPU is acceptable though slower).
