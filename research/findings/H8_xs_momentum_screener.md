# H8_xs_momentum_screener · Screener: relative momentum (and low volatility) across country and sector ETFs

Run 2026-12-23T20:47:43+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.45 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.867 > 0.05; placebo p 0.312 > 0.05)

Hypothesis: Ranking 9 US sectors and 16 country ETFs by their past 6-12 month return (optionally skipping the last
month, optionally blended with low volatility) and holding the top third, rebalanced monthly, beats the equally
weighted universe (long-only version) or the bottom third (long-short version), net of costs, out of sample.

Why someone pays for it: Cross-sectional momentum is the most replicated anomaly across markets (Jegadeesh-Titman 1993; Asness,
Moskowitz, Pedersen 2013 for countries). Slow diffusion of information across markets and herding; the low-volatility
leg is paid by leverage-constrained investors who overpay for high-beta assets (Frazzini-Pedersen 2014).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.228573 |
| Return / vol (ann.) | -0.022627 / 0.098991 |
| Max drawdown | -0.463294 |
| Newey-West t | -0.963215 |
| DSR (16 trials) | 0.003247 |
| PBO | 0.452 |
| Subperiod Sharpes | [-0.561712, 0.08991, -0.203371] |
| Bootstrap p | 0.867133 |
| Placebo p | 0.312292 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `L252_skip21_mom_ls`. Configs tried this run: 16.

Universe 26 ETFs: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, EWA, EWC, EWG, EWH, EWU, EWS, EWW, EWZ, EWT, EWY, EWP, EWI, EWQ, EWL, EWN, EWD, EWJ. Long-only versions are judged as the excess over the equally weighted universe.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.