# HB9_crypto_rates_filter · Hold BTC and ETH only while the US 2-year yield is not rising (swing macro filter)

Run 2026-12-25T21:04:54+00:00 UTC · status **rejected** (DSR 0.43 < 0.95; bootstrap p 0.356 > 0.05)

Hypothesis: Long BTC and ETH (equal weight) while the US 2-year Treasury yield (FRED DGS2, known the next day) has not
risen over the last L days, flat while it has risen by more than 10 bp, rebalanced weekly, beats holding the same coins at
the same average exposure, net of costs and funding, out of sample.

Why someone pays for it: Daily scan of 25 Dec: the 20-day change in the 2-year yield has a negative IC with BTC's next 5 days in
2014-20, 2021-23 and 2024-26 (-0.08 / -0.14 / -0.04; after removing momentum -0.09 / -0.13 / -0.06). The 2-year yield is
the market's path of Fed policy; crypto is the longest-duration, most liquidity-sensitive risk asset. Who pays:
leveraged holders forced to cut risk when funding costs and the dollar rise. For ETH the last period is flat (+0.01),
so the prior is moderate.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.136173 |
| Return / vol (ann.) | 0.043192 / 0.317186 |
| Max drawdown | -0.598142 |
| Newey-West t | 0.357624 |
| DSR (2 trials) | 0.428692 |
| PBO | 0.222 |
| Subperiod Sharpes | [0.441645, 0.587391, -0.87529] |
| Bootstrap p | 0.355644 |
| Placebo p | 0.0299 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `L60`. Configs tried this run: 2.

Flat when the 2-year yield rose more than 10 bp over L days; DGS2 used one day late.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.