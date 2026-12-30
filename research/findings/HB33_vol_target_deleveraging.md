# HB33_vol_target_deleveraging · Volatility-target deleveraging: after realised vol jumps, forced selling by vol-target and risk-parity funds weighs on equities for days

Run 2026-12-26T08:57:45+00:00 UTC · status **rejected** (DSR 0.17 < 0.95; PBO 0.56 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.456 > 0.05; placebo p 0.575 > 0.05)

Hypothesis: Volatility-targeting funds, risk-parity funds and variable annuities size equity exposure by trailing
realised volatility and rebalance gradually. When short-term volatility jumps above its long-run level, their rules force
them to sell over the following days, whatever the news. So when the 5-day realised vol of SPY is well above its 60-day
level, equities underperform over the next 5 days; when it is well below, they outperform (re-leveraging).

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.023418 |
| Return / vol (ann.) | 0.003156 / 0.134784 |
| Max drawdown | -0.577988 |
| Newey-West t | 0.110958 |
| DSR (4 trials) | 0.171412 |
| PBO | 0.5635 |
| Subperiod Sharpes | [-0.039799, -0.158898, 0.236247] |
| Bootstrap p | 0.455544 |
| Placebo p | 0.574751 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `short_h5`. Configs tried this run: 4.

SPY; 5-day / 60-day realised vol ratio; short above 1.5, long below 0.7 (ls).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.