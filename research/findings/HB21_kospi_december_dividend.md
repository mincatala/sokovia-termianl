# HB21_kospi_december_dividend · KOSPI December dividend buying: long into the last cum-dividend day of the year

Run 2026-12-26T08:35:28+00:00 UTC · status **rejected** (DSR 0.29 < 0.95; PBO 0.62 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.519 > 0.05; placebo p 0.844 > 0.05)

Hypothesis: Until the 2023 reform almost all Korean companies set the dividend record date on the last trading day of
December. Institutions run dividend-arbitrage programme buying (and passive funds reinvest) into the last cum-dividend day.
Long the KOSPI on that day (close to close), or over it and the 3 days before, earns more than an average day, net of costs.
Same structural family as HB20 (dividend reinvestment on a fixed record date), different market.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.008998 |
| Return / vol (ann.) | -0.000122 / 0.01361 |
| Max drawdown | -0.066505 |
| Newey-West t | -0.050444 |
| DSR (2 trials) | 0.288953 |
| PBO | 0.6205 |
| Subperiod Sharpes | [-0.427042, -0.598451, 0.361762] |
| Bootstrap p | 0.519481 |
| Placebo p | 0.843854 |
| Holdout | — |

Research sample ends 2025-12-24 06:00:00; best config on it: `cum_4days`. Configs tried this run: 2.

Yahoo ^KS11 closes; record date = last December trading day; T+2.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.