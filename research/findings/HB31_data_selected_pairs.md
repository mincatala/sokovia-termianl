# HB31_data_selected_pairs · Data-selected pairs: each month pick the most tightly linked ETF pairs of the past year and trade their z-score anomalies next month

Run 2026-12-26T08:54:20+00:00 UTC · status **rejected** (DSR 0.72 < 0.95)

Hypothesis: Pairs that moved together most closely over the past year share a common driver; a sudden gap between them is
more often a temporary liquidity or flow shock than news, and closes within days or weeks (Gatev, Goetzmann and Rouwenhorst
2006, distance method; Vidyamurthy 2004, cointegration method). Selecting pairs from the data only, without economic
judgement, and trading |z| > 2 back to the mean earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.396155 |
| Return / vol (ann.) | 0.010884 / 0.027475 |
| Max drawdown | -0.07162 |
| Newey-West t | 1.793156 |
| DSR (4 trials) | 0.723652 |
| PBO | 0.0065 |
| Subperiod Sharpes | [0.570495, -0.016445, 0.66297] |
| Bootstrap p | 0.034965 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `coint_5`. Configs tried this run: 4.

45 Yahoo ETFs; monthly formation 252 days; distance or Engle-Granger selection; |z|>2 entry, exit at 0, closed at month end.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.