# H2_stablecoin_liquidity · Stablecoin net issuance leads BTC

Run 2026-12-23T16:35:33+00:00 UTC · status **rejected** (DSR 0.36 < 0.95; PBO 0.53 > 0.3; bootstrap p 0.056 > 0.05)

Hypothesis: Fast growth of total stablecoin supply (7-30 day log change, z-scored on the past year) means new
dollars entering crypto; holding BTC only while it is above a threshold beats holding BTC with the same average
exposure, net of costs, out of sample.

Why someone pays for it: New stablecoins are minted when dollars arrive to buy crypto; the buying is spread over days, so the
issuance is public before all of it hits the price. Late buyers pay the early ones.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.54849 |
| Return / vol (ann.) | 0.24629 / 0.449033 |
| Max drawdown | -0.706315 |
| Newey-West t | 1.634838 |
| DSR (18 trials) | 0.36248 |
| PBO | 0.525 |
| Subperiod Sharpes | [0.197629, 0.549985, 1.220093] |
| Bootstrap p | 0.055944 |
| Placebo p | 0.026578 |
| Holdout | — |

Research sample ends 2025-12-23 02:00:00; best config on it: `n7_thr+0.5_long_flat`. Configs tried this run: 18.

Rank IC of the 14-day issuance z with forward BTC log returns (h: ic, t, n): 1d: 0.034, 1.90, 3118; 5d: 0.054, 1.35, 623; 10d: 0.033, 0.57, 311; 20d: 0.009, 0.11, 155

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.