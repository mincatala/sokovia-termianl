# HB25_cme_btc_expiry_window · CME bitcoin expiry: short BTC through the CF Benchmarks settlement hour on the last Friday of the month

Run 2026-12-26T08:43:25+00:00 UTC · status **rejected** (DSR 0.37 < 0.95; fewer than 2 of 3 subperiods positive; bootstrap p 0.437 > 0.05; placebo p 0.163 > 0.05)

Hypothesis: CME monthly bitcoin futures settle to the CME CF Bitcoin Reference Rate, computed from spot trades between
15:00 and 16:00 London on the last Friday of the month. Cash-and-carry funds (long spot or spot ETFs, short CME) that do not
roll unwind by selling spot inside that window to lock the basis. That selling pushes BTC down during the hour; it may come
back afterwards. Short BTC from 15:00 to 16:00 London on expiry Fridays (optionally long the next hour) earns a positive return.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.099495 |
| Return / vol (ann.) | 0.004048 / 0.040688 |
| Max drawdown | -0.076034 |
| Newey-West t | 0.19328 |
| DSR (2 trials) | 0.370229 |
| PBO | 0.1365 |
| Subperiod Sharpes | [-0.876961, 1.848618, -0.185254] |
| Bootstrap p | 0.436563 |
| Placebo p | 0.162791 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `short_window`. Configs tried this run: 2.

Binance 1h bars; 15:00-16:00 London on the last Friday of each month (CME BRR window).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.