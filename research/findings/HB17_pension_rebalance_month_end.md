# HB17_pension_rebalance_month_end · Month-end pension rebalancing: trade US equities against the month's stock-bond gap over the last business days

Run 2026-12-25T22:36:40+00:00 UTC · status **rejected** (DSR 0.73 < 0.95; PBO 0.60 > 0.3)

Hypothesis: Pension funds, target-date and balanced funds hold fixed stock/bond weights and rebalance at month end. When
equities have beaten Treasuries month to date, they sell equities into month end; when equities lagged, they buy. Taking
SPY with sign -sign(SPY month-to-date return - Treasury ETF month-to-date return), both measured at the close of business
day -4, and holding over the last 2 or 3 business days, earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.447664 |
| Return / vol (ann.) | 0.02525 / 0.056404 |
| Max drawdown | -0.143066 |
| Newey-West t | 1.839028 |
| DSR (4 trials) | 0.733292 |
| PBO | 0.5995 |
| Subperiod Sharpes | [0.489209, 0.369058, 0.496753] |
| Bootstrap p | 0.034965 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `TLT_last3`. Configs tried this run: 4.

Yahoo adjusted closes; signal at the close of business day -4; 2026 is the unseen holdout.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.