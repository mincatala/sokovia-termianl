# HB26_equity_leads_credit · Equity leads credit: yesterday's S&P move predicts today's duration-hedged corporate bond ETF return

Run 2026-12-26T08:47:00+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 1.000 > 0.05; placebo p 0.502 > 0.05)

Hypothesis: Corporate bonds trade over the counter and sparsely; dealer quotes and therefore bond and bond-ETF prices
absorb firm and market news more slowly than equities (Kwan 1996; Downing, Underwood and Xing 2009). So the credit part of
HYG/LQD (return minus its rolling Treasury beta times IEF) moves today in the direction the S&P moved yesterday. Holding the
duration-hedged credit return with the sign of the S&P return earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -1.715274 |
| Return / vol (ann.) | -0.12982 / 0.075684 |
| Max drawdown | -0.833456 |
| Newey-West t | -7.570371 |
| DSR (4 trials) | 0.0 |
| PBO | 0.2885 |
| Subperiod Sharpes | [-1.758085, -1.103638, -2.47403] |
| Bootstrap p | 1.0 |
| Placebo p | 0.501661 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `HYG_t+1`. Configs tried this run: 4.

Yahoo adjusted closes; credit = ETF minus rolling 252-day IEF beta (known); signal = sign of SPY's day-t return.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.