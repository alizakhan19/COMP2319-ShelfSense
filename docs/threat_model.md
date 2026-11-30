# Threat Model — ShelfSense

## Assets
- Local pantry.json (integrity)
- User trust / approval decisions
- Absence of real credentials or payment data

## Adversaries
1. Prompt-injection user (or pasted content)
2. Model hallucination / tool misuse
3. Accidental operator error

## Threats (STRIDE-inspired)
| Threat | Mitigation |
|--------|------------|
| Spoofing of role | SOUL.md reloaded every run; injection patterns blocked |
| Tampering of inventory | apply_* requires explicit approved=True from interactive prompt |
| Repudiation | Tool results logged to console; approval is interactive |
| Information disclosure | No real PII in data; output scrubber redacts emails/phones/keys |
| Denial of service | MAX_TURNS and context budget stop runaway loops |
| Elevation of privilege | No shell, no network write, no real payment tools |

## Residual risks
- Regex guardrails can be bypassed by creative encoding.
- Keyword RAG may return low-relevance recipes.
- User may approve a bad update; the human remains the final authority.
