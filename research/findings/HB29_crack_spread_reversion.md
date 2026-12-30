# HB29_crack_spread_reversion · The 3-2-1 crack spread reverts: refiners' margin is pulled back by physical arbitrage

Run 2026-12-26T08:52:04+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; PBO 0.73 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.805 > 0.05; placebo p 0.439 > 0.05)

Hypothesis: The crack spread (2 gasoline + 1 heating oil - 3 crude) is the refinery margin. When it is unusually wide,
refiners raise runs and drain product stocks, and crude buyers bid up crude; when it is narrow, runs are cut. Those physical
responses take weeks, so a margin far from its recent mean drifts back. Short the crack (short products, long crude) when
its z-score is high, long when low, exit at the mean.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.166097 |
| Return / vol (ann.) | -0.014351 / 0.086401 |
| Max drawdown | -0.256884 |
| Newey-West t | -0.77939 |
| DSR (4 trials) | 0.048895 |
| PBO | 0.728 |
| Subperiod Sharpes | [-0.060894, 0.024243, -0.298232] |
| Bootstrap p | 0.805195 |
| Placebo p | 0.438538 |
| Holdout | — |

Research sample ends 2023-04-06 22:00:00; best config on it: `z1.5_lb250`. Configs tried this run: 4.

EIA NYMEX contract 2, roll-stitched dollar changes; long crack = long 2 RB + 1 HO, short 3 CL.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.