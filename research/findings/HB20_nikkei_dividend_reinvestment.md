# HB20_nikkei_dividend_reinvestment · Nikkei 225 dividend reinvestment: up on the last cum-dividend day of March and September, given back on the ex day

Run 2026-12-26T08:29:45+00:00 UTC · status **rejected** (PBO 0.32 > 0.3)

Hypothesis: Most Japanese companies pay dividends to holders of record at the end of March and September. Passive Nikkei and
TOPIX funds accrue the dividend on the ex date and, to stay fully invested, buy index futures at the close of the last
cum-dividend day. That buying lifts the index into that close; the ex day gives it back. Long the Nikkei on the last
cum-dividend day (close to close), optionally short on the ex day, earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.833027 |
| Return / vol (ann.) | 0.021352 / 0.025632 |
| Max drawdown | -0.036878 |
| Newey-West t | 3.061754 |
| DSR (2 trials) | 0.999725 |
| PBO | 0.3175 |
| Subperiod Sharpes | [0.353321, 1.395823, 0.636091] |
| Bootstrap p | 0.003996 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-25 06:00:00; best config on it: `cum_long_ex_short`. Configs tried this run: 2.

Yahoo ^N225 closes; last cum-dividend day from the record date and the settlement cycle (T+3, T+2 from 16 Jul 2019).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.