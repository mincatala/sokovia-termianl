# H19_crypto_xs_momentum · Cross-sectional momentum across Hyperliquid perps, market neutral

Run 2026-12-24T11:43:06+00:00 UTC · status **rejected** (DSR 0.23 < 0.95; PBO 0.35 > 0.3; bootstrap p 0.280 > 0.05)

Hypothesis: Among the 30 Hyperliquid perps with the highest trailing 30-day dollar volume (decided each day from
data known then, delisted coins included, at least 60 days listed), going long the 6 with the best past L-day return
and short the 6 with the worst (L = 7, 14, 28), equal weight, dollar neutral, rebalanced every 1 or 7 days, earns a
positive return net of taker costs and of the funding each leg pays or receives, out of sample.
Liu, Tsyvinski & Wu (2022) find 1-4 week momentum among the main crypto factors.

Why someone pays for it: Attention moves slowly across coins: a narrative (L2s, memes, AI, RWA) lifts the leaders first and
the followers later, while capital leaves losers in steps. Late chasers and holders who are slow to cut pay for it.
Against it: the longs usually pay high funding, which the test charges.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.445817 |
| Return / vol (ann.) | 0.314215 / 0.704808 |
| Max drawdown | -0.600564 |
| Newey-West t | 0.573979 |
| DSR (6 trials) | 0.230054 |
| PBO | 0.35 |
| Subperiod Sharpes | [-1.341827, 1.269237, 1.389687] |
| Bootstrap p | 0.27972 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `L14_reb1`. Configs tried this run: 6.

Universe: 133 coins entered the top 30 at some point; 235 perps in the file (delisted included). Annual gross / funding / costs per config (whole sample): L7_reb1 (0.815, -0.065, 0.28); L7_reb7 (0.507, -0.049, 0.1); L14_reb1 (1.136, -0.071, 0.201); L14_reb7 (0.734, -0.081, 0.073); L28_reb1 (0.81, -0.036, 0.147); L28_reb7 (0.256, -0.006, 0.055).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.