# HB22_jpy_fiscal_repatriation · Japanese fiscal-period repatriation: long yen in the second half of March and September

Run 2026-12-26T08:36:13+00:00 UTC · status **rejected** (DSR 0.07 < 0.95; PBO 0.48 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.863 > 0.05; placebo p 0.688 > 0.05)

Hypothesis: Japanese companies close their fiscal year at the end of March and the half year at the end of September.
To book foreign earnings and dress balance sheets they convert dollars into yen in the last weeks before those dates, a
flow that does not care about price. Long JPY against USD (short USDJPY) from the 10th business day of March and September
to the last business day earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.203708 |
| Return / vol (ann.) | -0.005776 / 0.028352 |
| Max drawdown | -0.139272 |
| Newey-West t | -1.126247 |
| DSR (2 trials) | 0.074411 |
| PBO | 0.4815 |
| Subperiod Sharpes | [-0.40108, 0.532649, -0.565122] |
| Bootstrap p | 0.863137 |
| Placebo p | 0.687708 |
| Holdout | — |

Research sample ends 2025-12-18 17:00:00; best config on it: `from_bd10`. Configs tried this run: 2.

FRED H.10 noon rates; window from business day 10 or 15 to month end of March and September.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.