# H4_gex_intraday_vol · Dealer gamma (GEX) sets next-day S&P behaviour: momentum when short gamma, reversal when long

Run 2026-12-23T20:15:00+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.48 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.961 > 0.05; placebo p 0.907 > 0.05)

Hypothesis: When dealers are short gamma (SqueezeMetrics GEX low, z on its past 1-2 years) they hedge with the move,
so the S&P 500 tends to continue the previous day's direction and intraday ranges widen; when they are long gamma
they hedge against it and the index mean-reverts. Trading the previous day's sign with or against it by the GEX
regime, open to open, earns money net of costs out of sample.

Why someone pays for it: Option dealers delta-hedge mechanically. Short gamma forces them to buy rallies and sell declines,
long gamma the opposite; their flow is predictable and the counterparty is the dealer hedging book.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.627308 |
| Return / vol (ann.) | -0.102 / 0.162599 |
| Max drawdown | -0.661778 |
| Newey-West t | -1.8227 |
| DSR (18 trials) | 8.6e-05 |
| PBO | 0.477 |
| Subperiod Sharpes | [-0.375967, -0.269554, -1.365917] |
| Bootstrap p | 0.961039 |
| Placebo p | 0.906977 |
| Holdout | — |

Research sample ends 2025-12-23 14:30:00; best config on it: `win252_high_only_thr+0.0`. Configs tried this run: 18.

Vol claim: rank corr of GEX z with the same day's high-low range -0.52 (n 3809); after removing yesterday's range -0.26. Negative = low gamma, wider ranges.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.