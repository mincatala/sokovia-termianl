# H25_calendar_month_seasonality · Same-calendar-month seasonality across 45 ETFs (Pictet 'Enhanced Seasonality'; Heston-Sadka 2008, Keloharju-Linnainmaa-Nyberg 2016)

Run 2026-12-24T14:03:41+00:00 UTC · status **rejected** (DSR 0.15 < 0.95; PBO 0.38 > 0.3; bootstrap p 0.476 > 0.05; placebo p 0.365 > 0.05)

Hypothesis: At each month-end, ranking the ETFs by their average return in the coming calendar month over past years
(at least 8 years of that month known) and holding long the top n / short the bottom n, equal weight, for one month,
earns a positive net Sharpe out of sample.

Why someone pays for it: Recurring calendar flows (tax, dividends, window dressing, seasonal demand in commodities and countries).
Documented in single stocks and country indices; Keloharju et al. argue much of it is risk premia that vary by month, which
would also survive. Prior 10 %: weaker in ETFs and the literature finds a small spread.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.006215 |
| Return / vol (ann.) | 0.001143 / 0.183869 |
| Max drawdown | -0.404074 |
| Newey-West t | 0.023477 |
| DSR (4 trials) | 0.15131 |
| PBO | 0.3755 |
| Subperiod Sharpes | [0.116256, 0.034644, -0.124859] |
| Bootstrap p | 0.475524 |
| Placebo p | 0.365449 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `winall_n5`. Configs tried this run: 4.

Universe 45 ETFs. Daily pnl correlation with 12-month long-short momentum: {'win10_n5': -0.055, 'win10_n9': -0.088, 'winall_n5': -0.09, 'winall_n9': -0.089}.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.