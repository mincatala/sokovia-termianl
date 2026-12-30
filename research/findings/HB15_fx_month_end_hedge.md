# HB15_fx_month_end_hedge · Month-end FX hedge rebalancing: sell the dollar into month end after US equities rose, buy it after they fell

Run 2026-12-25T22:33:12+00:00 UTC · status **rejected** (holdout Sharpe -0.36 <= 0)

Hypothesis: Foreign investors who hold US equities with currency hedges reset the hedges at the month-end fix. After a
month in which US equities rose, the hedges are too small and they sell dollars forward; after a fall, they buy
dollars. Holding the 6-currency basket (EUR, GBP, JPY, CHF, CAD, AUD vs USD) long when the S&P 500 month-to-date
return (known at the close of business day -4) is positive and short when negative, over the last 2 or 3 business
days of the month (noon New York rates), earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.753375 |
| Return / vol (ann.) | 0.016069 / 0.021329 |
| Max drawdown | -0.050684 |
| Newey-West t | 3.516748 |
| DSR (4 trials) | 0.994223 |
| PBO | 0.283 |
| Subperiod Sharpes | [1.109083, 1.055839, -0.117644] |
| Bootstrap p | 0.000999 |
| Placebo p | 0.003322 |
| Holdout | {'sharpe_ann': -0.356182, 'T': 250, 'from': '2025-12-18 17:00:00'} |

Research sample ends 2025-12-18 17:00:00; best config on it: `last2_basket`. Configs tried this run: 4.

FRED H.10 noon New York rates; S&P month-to-date at the close of business day -4.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.