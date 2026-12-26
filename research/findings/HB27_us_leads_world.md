# HB27_us_leads_world · The US leads the world: last month's S&P 500 return predicts next month's international equities

Run 2026-12-26T08:47:03+00:00 UTC · status **rejected** (DSR 0.04 < 0.95; PBO 0.59 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.805 > 0.05; placebo p 0.492 > 0.05)

Hypothesis: News about the world economy shows up first in US prices; investors in other markets absorb it gradually
(Rapach, Strauss and Zhou 2013: lagged US returns predict other countries' monthly returns beyond their own lags). Holding
international equities (EFA developed ex-US, EEM emerging) next month with the sign of the S&P 500's return this month
earns more than the exposure-matched benchmark.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.191701 |
| Return / vol (ann.) | -0.036503 / 0.190417 |
| Max drawdown | -0.724143 |
| Newey-West t | -0.758293 |
| DSR (4 trials) | 0.038231 |
| PBO | 0.5865 |
| Subperiod Sharpes | [-0.159653, 0.076792, -0.551254] |
| Bootstrap p | 0.805195 |
| Placebo p | 0.491694 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `EFA_LS`. Configs tried this run: 4.

Yahoo adjusted closes; signal = sign of last month's S&P 500 return.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.