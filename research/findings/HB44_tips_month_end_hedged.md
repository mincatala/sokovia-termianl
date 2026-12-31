# HB44_tips_month_end_hedged · TIPS month-end extension beyond nominals: TIPS outperform duration-matched Treasuries in the last days of the month

Run 2026-12-26T09:17:06+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.727 > 0.05)

Hypothesis: TIPS index funds (Bloomberg US TIPS index) extend duration at each month end, like nominal index funds, but the
TIPS market is about 1/15 of the nominal market, so the forced buying moves TIPS more than nominals. Holding TIPS hedged
with nominal Treasuries over the last days of the month earns a positive return.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.149325 |
| Return / vol (ann.) | -0.002022 / 0.013544 |
| Max drawdown | -0.06351 |
| Newey-West t | -0.478386 |
| DSR (4 trials) | 0.05285 |
| PBO | 0.197 |
| Subperiod Sharpes | [0.093898, -0.218753, -0.311678] |
| Bootstrap p | 0.727273 |
| Placebo p | 0.023256 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `tipief_last3`. Configs tried this run: 4.

TIP hedged with IEF beta, or FRED 10y breakeven return; last k trading days of each month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.