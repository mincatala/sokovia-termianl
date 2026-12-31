# HB51_macro_release_premium · Macro announcement premium in Treasuries: hold duration only on payroll and CPI release days

Run 2026-12-26T09:43:02+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.946 > 0.05; placebo p 0.528 > 0.05)

Hypothesis: Treasury excess returns are higher on days of scheduled macro announcements (Jones, Lamont and Lumsdaine 1998,
JFE): investors who hold duration through the release bear the risk of the news and are paid a premium for it. This is
the same mechanism as the FOMC window (HB49), applied to the two largest US releases. Holding 5y or 10y duration only
from the close before to the close of the release day (payrolls and CPI at 8:30 ET) earns more than holding it on
random days.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.378558 |
| Return / vol (ann.) | -0.009451 / 0.024965 |
| Max drawdown | -0.18486 |
| Newey-West t | -1.523841 |
| DSR (4 trials) | 0.005473 |
| PBO | 0.152 |
| Subperiod Sharpes | [-0.459267, -0.384005, -0.331129] |
| Bootstrap p | 0.946054 |
| Placebo p | 0.528239 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `10y_nfp_cpi`. Configs tried this run: 4.

FRED CMT; long duration on payroll / CPI release days (ALFRED vintage dates).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.