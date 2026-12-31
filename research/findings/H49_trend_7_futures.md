# H49 · Trend on seven commodity futures, equal risk — REJECTED

Registered 30 Dec 2026 (`research/hypotheses/H49_trend_7_futures.toml`). Script and outputs:
`/mnt/project-files/oil-sesion/barrido/` (`h49.py`, `h49_discovery.txt`, `h49_holdout.txt`, `equity_h49.png`).

2001-2024, net 11 bp, one-day lag, roll-window returns zeroed: L20 Sharpe 0.02 · L60 0.08 · L120 0.31 · L250 0.32 ·
average 0.25; equal-risk buy and hold 0.25. Chosen L250: alpha vs buy and hold +1.6 %/yr, t 1.12; PBO 0.67;
DSR (120 trials) 0.15; 25 bp Sharpe 0.22. (Random-sign placebo p 0.00 is not informative: random weekly signs pay far
more turnover.) Holdout 2025-26, run once: L250 Sharpe -0.11 vs buy and hold 1.14. Rejected at the research stage.
