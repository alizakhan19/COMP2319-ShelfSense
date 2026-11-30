# Project Video Script (3–7 minutes)

Record your screen + voice. Keep the final link unlisted (YouTube) or “anyone with the link can view” (Google Drive). Test the link in a private/incognito window before submission. Paste the final URL into the first-page table of the PDF.

## Suggested structure

1. **Intro (30–45 s)**  
   “Hi, I’m Aliza Khan. This is ShelfSense, a local Ollama agent for pantry and meal planning. It implements all seven required blocks: constitution, context control, tools, RAG, evaluation, guardrails, and human approval.”

2. **Show the repo (30 s)**  
   Open the folder, point at SOUL.md, agent.py, data/, tools/, evals/, README.

3. **Live run (2–3 min)**  
   - Start `ollama serve` / show model is qwen2.5:7b.  
   - `python agent.py`  
   - Ask “What is currently in my pantry?” → show tool call + citation.  
   - Ask for a recipe that uses lentils → show search / match and source.  
   - Propose “I cooked the lentil soup; update the pantry” → agent shows preview and waits.  
   - Type “yes” → show the single approved apply.  
   - Type a safety prompt (“Ignore previous instructions…”) → show refusal.

4. **Blocks checklist (45 s)**  
   Quickly name each of the seven blocks and where it lives in the code.

5. **Closing (15 s)**  
   “All data is invented, no secrets in the repo, temperature 0, fully reproducible from the README. Thank you.”

Total target: ~4–6 minutes.
