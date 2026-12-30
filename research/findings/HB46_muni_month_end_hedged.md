# HB46_muni_month_end_hedged · Muni month-end extension: municipal bonds outperform Treasuries in the last days of the month

Run 2026-12-26T09:17:11+00:00 UTC · status **passed**

Hypothesis: Muni index funds and benchmarked SMAs extend duration at month end with the Bloomberg Municipal index; the muni
market is narrow and slow, so that forced demand lifts munis relative to Treasuries in the last days of the month.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 2.058596 |
| Return / vol (ann.) | 0.021346 / 0.010369 |
| Max drawdown | -0.016288 |
| Newey-West t | 8.102421 |
| DSR (4 trials) | 0.999636 |
| PBO | 0.0 |
| Subperiod Sharpes | [2.672855, 1.342388, 2.160988] |
| Bootstrap p | 0.000999 |
| Placebo p | 0.003322 |
| Holdout | {'sharpe_ann': 2.449823, 'T': 251, 'from': '2025-12-21 21:00:00'} |

Research sample ends 2025-12-21 21:00:00; best config on it: `VWITX_last3`. Configs tried this run: 4.

VWITX/MUB hedged with IEF beta; last k trading days of each month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.