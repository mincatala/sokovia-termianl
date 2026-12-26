# HB36_equity_next_day_reversal · Equity next-day reversal: fade today's equity market move over tomorrow

Run 2026-12-26T09:02:30+00:00 UTC · status **rejected** (DSR 0.25 < 0.95; PBO 0.77 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.339 > 0.05)

Hypothesis: The lead-lag scan of 26 Dec 2026 found that 83 % of significant lag-1 links are negative equity-to-equity
links, i.e. the equity market partly reverses the next day (SPY lag-1 autocorrelation -0.10, -0.06, -0.02, -0.19, -0.06 in
2004-09 ... 2023-25). Mechanism: end-of-day forced flows (leveraged ETF rebalancing, dealer hedging, vol-target funds)
overshoot the close and liquidity providers are paid to absorb them. Hold the market tomorrow against today's sign.
Overlaps HB32 (fade days above 1-2 sigma in SPY/QQQ/IWM, rejected); this adds every day and a broad basket.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.101401 |
| Return / vol (ann.) | 0.013319 / 0.131353 |
| Max drawdown | -0.346206 |
| Newey-West t | 0.373324 |
| DSR (4 trials) | 0.246421 |
| PBO | 0.7705 |
| Subperiod Sharpes | [-0.15448, 0.609326, -0.224414] |
| Bootstrap p | 0.338661 |
| Placebo p | 0.009967 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `basket_all`. Configs tried this run: 4.

Fade today's SPY / equal-weight equity ETF basket move over the next day.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.