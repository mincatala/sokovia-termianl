# HB54_fomc_minutes_day · FOMC minutes day: Treasury yields fall when the minutes of the last meeting are released

Run 2026-12-26T09:43:35+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; PBO 0.92 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.867 > 0.05; placebo p 0.834 > 0.05)

Hypothesis: If the FOMC window works through Fed communication revising the expected path and resolving uncertainty,
the second scheduled communication of each meeting, the minutes released three weeks later at 14:00 ET, should carry a
smaller version of the same premium. Hold 10y or 30y duration from the close before to the close of the minutes day.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.312239 |
| Return / vol (ann.) | -0.00448 / 0.014349 |
| Max drawdown | -0.079003 |
| Newey-West t | -1.050469 |
| DSR (4 trials) | 0.014281 |
| PBO | 0.9185 |
| Subperiod Sharpes | [-0.317852, 0.210018, -0.642917] |
| Bootstrap p | 0.867133 |
| Placebo p | 0.833887 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `30y_M`. Configs tried this run: 4.

FRED CMT; long duration on FOMC minutes days (meeting + 21 days).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.