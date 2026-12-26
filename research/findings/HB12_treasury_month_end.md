# HB12_treasury_month_end · Treasury month-end effect: long TLT or IEF over the last trading days of each month

Run 2026-12-25T21:38:13+00:00 UTC · status **rejected** (DSR 0.95 < 0.95; PBO 0.47 > 0.3)

Hypothesis: Long Treasury ETFs earn more over the last few trading days of each month than on other days. Hold TLT
(or IEF) from the close N+1 trading days before month end to the close of the last trading day, flat otherwise; the
calendar is known in advance so trades are at the close (MOC). Net of 2 bp per trade, the excess over an
exposure-matched buy-and-hold is positive.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.813124 |
| Return / vol (ann.) | 0.034324 / 0.042212 |
| Max drawdown | -0.057433 |
| Newey-West t | 3.323028 |
| DSR (8 trials) | 0.949227 |
| PBO | 0.468 |
| Subperiod Sharpes | [0.854869, 0.77095, 0.813906] |
| Bootstrap p | 0.000999 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `IEF_last3`. Configs tried this run: 4.

Calendar known in advance: trades at the close (MOC). Yahoo adjusted closes (dividends included).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.