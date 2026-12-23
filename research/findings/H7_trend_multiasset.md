# H7_trend_multiasset · Long-term trend across asset classes (time-series momentum)

Run 2026-12-23T20:46:55+00:00 UTC · status **rejected** (DSR 0.47 < 0.95; PBO 0.52 > 0.3; bootstrap p 0.065 > 0.05)

Hypothesis: An asset whose own return over the past 3-12 months is positive keeps rising more often than not over the
next month, across equities, bonds, credit, gold, commodities and currencies. Long assets in an uptrend and short
(or flat) assets in a downtrend, each sized to 10 % annual volatility and rebalanced weekly, beats the same assets
held long with the same average net exposure, net of costs, out of sample.

Why someone pays for it: Investors under-react to news and then chase it; central banks and hedgers move slowly; trend followers are
paid for providing liquidity in crises (crisis alpha). Moskowitz, Ooi and Pedersen (2012); Hurst, Ooi and Pedersen
(2017, a century of evidence).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.372209 |
| Return / vol (ann.) | 0.008022 / 0.021551 |
| Max drawdown | -0.056173 |
| Newey-West t | 1.511291 |
| DSR (8 trials) | 0.468843 |
| PBO | 0.52 |
| Subperiod Sharpes | [0.280899, 0.573657, 0.276886] |
| Bootstrap p | 0.064935 |
| Placebo p | 0.013289 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `Lblend_lf`. Configs tried this run: 8.

Raw (not excess) full-sample Sharpe of two configs, for context: {'L252_ls': 0.68, 'Lblend_ls': 0.68}. Long-only same-risk benchmark Sharpe 0.95. The gate judges the excess over it.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.