# HB16_euro_govt_month_end · Euro government bond month-end: long euro sovereign bonds over the last business days of each month

Run 2026-12-25T22:35:56+00:00 UTC · status **rejected** (DSR 0.46 < 0.95; bootstrap p 0.080 > 0.05)

Hypothesis: Euro government bond indices (Bloomberg Euro Aggregate Treasury, ICE/FTSE EMU) extend their duration at each
month end, when new long issues enter. Index-tracking and benchmarked funds buy duration on the last days of the month.
Holding a euro government bond ETF (Xetra close) over the last 2 or 3 business days of each month earns more than its
average day, net of costs. Same mechanism as HB12/HB13 in US Treasuries, different market.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.429865 |
| Return / vol (ann.) | 0.01623 / 0.037755 |
| Max drawdown | -0.060293 |
| Newey-West t | 1.508293 |
| DSR (8 trials) | 0.456945 |
| PBO | 0.017 |
| Subperiod Sharpes | [-0.142395, 0.522099, 0.781506] |
| Bootstrap p | 0.07992 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 16:30:00; best config on it: `last3_EXX6`. Configs tried this run: 4.

Yahoo adjusted Xetra closes; 2026 is the unseen holdout.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.