# HB19_month_end_xgb_filter · XGBoost timing of the Treasury month-end trade: trade the last 3 days only when the model expects a gain

Run 2026-12-26T07:39:18+00:00 UTC · status **rejected** (placebo p 0.229 > 0.05)

Hypothesis: The month-end duration bid (HB12) is not equally strong every month (2026: 5 of 11 trades won). An XGBoost
regression on state variables known at the close of business day -4 (5-year yield month-to-date, 3- and 12-month
changes, level, 10y-2y slope, 20-day yield volatility, S&P 500 month-to-date and 20-day volatility, month of quarter,
calendar month, previous month-end return, and in one feature set the month's coupon auction supply) predicts the
5-year excess return over the last 3 business days. Trading only on a positive forecast (or with its sign) beats
holding every month-end, measured against the exposure-matched benchmark.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.215912 |
| Return / vol (ann.) | 0.015071 / 0.012395 |
| Max drawdown | -0.025946 |
| Newey-West t | 4.915745 |
| DSR (4 trials) | 0.999957 |
| PBO | 0.0065 |
| Subperiod Sharpes | [1.285029, 1.631867, 0.884912] |
| Bootstrap p | 0.000999 |
| Placebo p | 0.229236 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `supply_LF`. Configs tried this run: 4.

5-year par excess returns from FRED yields; XGBoost retrained each January on closed month-ends only.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.