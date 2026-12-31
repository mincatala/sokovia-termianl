# H50 · Moving-average trend with a volume filter, seven commodity futures — REJECTED

Registered 30 Dec 2026 (`research/hypotheses/H50_ma_volume_7_futures.toml`). Outputs in `/mnt/project-files/oil-sesion/barrido/`
(`h50.py`, `h50_discovery.txt`, `h50_holdout.txt`, `equity_h50.png`).

2001-2024 (net 11 bp, one-day lag, roll-window returns zeroed): all 10 configs between Sharpe -0.04 and 0.17, every one
negative in 2016-2024; equal-risk buy and hold 0.25. Volume filter adds +0.03 Sharpe on average and cuts max drawdown
from ~26 % to ~18 % (mostly by being flat more often). Chosen SMA200 + volume: alpha +0.7 %/yr, t 0.62; PBO 0.82;
DSR (130 trials) 0.04; at 25 bp -0.09. Holdout 2025-26 once: Sharpe 1.30 (buy and hold 1.14), two trending years;
the research stage had already failed, so rejected.
