# HB28_cointegrated_pairs · Cointegrated pairs with an economic link: trade the z-score of the spread back to its mean

Run 2026-12-26T08:49:50+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; PBO 0.39 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.698 > 0.05; placebo p 0.498 > 0.05)

Hypothesis: Two assets driven by the same economic factor (same commodity exposure, same currency union, same rate
curve) cannot drift apart for long: when the spread between them (log price A minus hedge ratio times log price B) moves
far from its recent mean, flows that hit one market first (country fund flows, sector rotation, liquidity shocks) are later
undone. Short the rich leg and buy the cheap leg when the z-score of the spread passes an entry level; exit at the mean.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.12984 |
| Return / vol (ann.) | -0.000691 / 0.005322 |
| Max drawdown | -0.030523 |
| Newey-West t | -0.594483 |
| DSR (4 trials) | 0.054583 |
| PBO | 0.3935 |
| Subperiod Sharpes | [-0.052558, -0.388475, -0.017082] |
| Bootstrap p | 0.698302 |
| Placebo p | 0.498339 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `z2.0_coint`. Configs tried this run: 4.

Yahoo adjusted closes; monthly OLS hedge ratio and Engle-Granger ADF on 252 days; 60-day z; 8 economically linked pairs.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.