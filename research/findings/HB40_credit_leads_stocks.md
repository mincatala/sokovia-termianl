# HB40_credit_leads_stocks · Credit leads stocks: a widening of corporate spreads last month predicts lower equity returns next month

Run 2026-12-26T09:07:22+00:00 UTC · status **rejected** (DSR 0.26 < 0.95; PBO 0.55 > 0.3; bootstrap p 0.305 > 0.05; placebo p 0.246 > 0.05)

Hypothesis: Corporate bond investors (insurers, banks, credit funds) are better informed about default risk and
financing conditions, and credit spreads contain information about future activity (Gilchrist and Zakrajsek 2012); equity
investors incorporate it with a delay. Hold the S&P 500 next month against the sign of last month's (or 3 months') change in
the Baa-minus-10y spread.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.081484 |
| Return / vol (ann.) | 0.007977 / 0.097902 |
| Max drawdown | -0.316336 |
| Newey-West t | 0.446998 |
| DSR (4 trials) | 0.256777 |
| PBO | 0.552 |
| Subperiod Sharpes | [0.229283, -0.220164, 0.141424] |
| Bootstrap p | 0.304695 |
| Placebo p | 0.245847 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `lb1_lf`. Configs tried this run: 4.

Baa-10y spread month-end change; S&P 500 next month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.