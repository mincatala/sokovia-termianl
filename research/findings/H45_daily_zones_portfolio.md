# H45 · Daily zones of the oil chart as a seven-market portfolio — REJECTED (holdout)

Registered 30 Dec 2026 (`research/hypotheses/H45_daily_zones_portfolio.toml`) after the thread's exploration (WTI daily
zones looked good; once contract-roll dates are removed WTI alone is +26 bp, t 0.5). Scripts and outputs:
`/mnt/project-files/oil-sesion/zonas/h45/` (`h45.py`, `h45_discovery.txt`, `h45_holdout.txt`, trades CSVs).

Discovery 2000-2024 (official expiry windows, 259 trades on CL BZ HO RB NG GC HG):
- Buy zones +99 bp (t 3.3), sell zones +40 bp (t 1.5). EQ portfolio, 1 % risk a trade: +1.9 %/yr, Sharpe 0.53.
- Portfolio methods out of sample 2006-2024: EQ 0.68 · IVOL 0.70 · PERF 0.77 · TV 0.73; walk-forward selection 0.64.
  PERF chosen for the holdout.
- ML meta-filter (logit, LightGBM, yearly walk-forward): both lower the Sharpe (0.49, 0.42 vs 0.70) and random filters
  with the same take rate do as well (p 0.79, 0.92). Not adopted.
- DSR with 46 trials 0.70-0.77 (< 0.95). Earlier: 144-setting family 93 % positive, PBO 0.01, random-zone placebo p 0.00.

Holdout 2025-01..2026-12, run once: 15 trades, -115 bp a trade, hit 40 %, PERF portfolio -3.8 %/yr (Sharpe -1.03).
Rejected. Not re-tuned. With the DSR threshold at 0.70 (30 Dec) the research stage would pass (0.77); the holdout still fails. Nothing goes to the terminal or the bot.

**Correction (30 Dec, later):** every daily-zone result in H45-H48 let the target count on the entry bar, where the
high (or low) may have traded before the limit fill. Without that bar (`/mnt/project-files/oil-sesion/zonas/h45/fixcheck.py`)
the H45 rule is -33 bp (2001-15), +5 bp (2016-24), -156 bp (2025-26); the "edge" was that look-ahead. The 1h/5m tests
earlier the same day had the same flaw and were negative anyway.
