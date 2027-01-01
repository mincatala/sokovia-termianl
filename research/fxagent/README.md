# Claude FX agent · backtest without look-ahead

Pau, 31 Dec 2026: Claude thinks with the terminal's economic theory and proposes FX swing trades; backtest first.

- `playbook.md`: the theory and the rules of decision and construction (no research verdicts: those were learned with
  hindsight). It is the agent's system prompt; its hash is stored with every decision.
- `dossier.py`: weekly point-in-time dossier (H.10 noon fix), dates and levels hidden.
- `run.py control`: the same playbook as a code checklist, no AI, 2001-2026.
- `run.py probe 60`: can Claude tell the year or the next move from a dossier? If yes, the pre-cutoff backtest counts little.
- `run.py agent FROM TO`: Claude decides every week. Clean test: 2026-07-01 → 2026-12-31 (after the knowledge cutoff), then forward.

Run on the PC: the default backend is Groq's free API (`openai/gpt-oss-120b`, knowledge cutoff June 2024, so the clean test is 2024-07-01 → 2026-12-31) with the Groq key already saved by the terminal in config.json (never printed). Other backends: `FXAGENT_BACKEND=cli` (Claude Code) or `api` (Anthropic API):

    pip install pandas pyarrow numpy      (plus anthropic for the api backend)
    set FXAGENT_DATA=<folder with the data bundle>      (Windows; export on Linux)
    python research/fxagent/run.py probe 60             (~60 calls)
    python research/fxagent/run.py agent 2024-07-01 2026-12-31   (clean for gpt-oss; resumes after a rate limit)
    python research/fxagent/run.py agent 2001-01-02 2026-06-30   (approximate, ~1,300 calls)

Paper only. Scenarios with levels, not investment advice.
