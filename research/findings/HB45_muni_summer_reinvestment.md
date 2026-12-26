# HB45_muni_summer_reinvestment · Muni summer reinvestment: municipal bonds outperform Treasuries in June-July, when coupons and redemptions must be reinvested

Run 2026-12-26T09:17:08+00:00 UTC · status **rejected** (DSR 0.82 < 0.95; bootstrap p 0.054 > 0.05; placebo p 0.246 > 0.05)

Hypothesis: A large share of the year's municipal coupons and principal is paid on 1 June and 1 July (and again around
1 December/January). Muni funds, separately managed accounts and retail ladders must reinvest that cash in a market where new
issuance does not keep pace, so muni yields fall relative to Treasuries in those months.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.53486 |
| Return / vol (ann.) | 0.006327 / 0.01183 |
| Max drawdown | -0.03769 |
| Newey-West t | 1.541176 |
| DSR (4 trials) | 0.815374 |
| PBO | 0.085 |
| Subperiod Sharpes | [0.128597, 0.604713, 0.815019] |
| Bootstrap p | 0.053946 |
| Placebo p | 0.245847 |
| Holdout | — |

Research sample ends 2025-12-21 21:00:00; best config on it: `VWITX_junjul_decjan`. Configs tried this run: 4.

VWITX/MUB hedged with IEF beta; June-July (and December-January) windows.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.