# HB24_funding_settlement_hour · Funding settlement hour: when funding is high, longs close before the 00/08/16 UTC payment and reopen after

Run 2026-12-26T08:43:12+00:00 UTC · status **rejected** (DSR 0.02 < 0.95; PBO 0.49 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.954 > 0.05)

Hypothesis: Binance perpetual funding is paid by whoever holds the position at the settlement instant (00:00, 08:00,
16:00 UTC). When funding is high and positive, leveraged longs avoid paying it by closing in the hour before and reopening
after. That pushes BTC down in the hour before settlement and up in the hour after. Short the hour before (and long the hour
after) when the last settled funding is in the top quarter of its history so far.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.845315 |
| Return / vol (ann.) | -0.05147 / 0.060888 |
| Max drawdown | -0.210886 |
| Newey-West t | -1.601441 |
| DSR (2 trials) | 0.0167 |
| PBO | 0.488 |
| Subperiod Sharpes | [0.272645, -1.483715, -0.611164] |
| Bootstrap p | 0.954046 |
| Placebo p | 0.023256 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `short_before`. Configs tried this run: 2.

Binance 1h bars; signal from the last settled funding vs its expanding 75th percentile.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.