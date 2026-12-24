# H18_crypto_trend · Trend on BTC and ETH: hold only above the moving average

Run 2026-12-24T11:37:01+00:00 UTC · status **rejected** (DSR 0.20 < 0.95; PBO 0.64 > 0.3; bootstrap p 0.260 > 0.05)

Hypothesis: Holding BTC or ETH only while its daily close is above its n-day simple moving average (n = 20, 50,
100, 200), flat otherwise, beats holding the coin with the same average exposure, net of spot costs, out of sample.
Time-series momentum is the most cited crypto anomaly (Liu & Tsyvinski 2021); this asks whether it survives the
house benchmark, which takes away the market's drift.

Why someone pays for it: Crypto investors under-react to news and then chase: flows arrive in waves (retail, then funds), so a
move tends to continue for weeks. Late buyers in the wave pay the early ones; the trend follower also sidesteps part
of the 70-80 % drawdowns, which leveraged holders are forced to sell into.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.237873 |
| Return / vol (ann.) | 0.097949 / 0.411773 |
| Max drawdown | -0.619384 |
| Newey-West t | 0.622262 |
| DSR (8 trials) | 0.198985 |
| PBO | 0.642 |
| Subperiod Sharpes | [0.346237, 0.271085, 0.058885] |
| Bootstrap p | 0.25974 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 02:00:00; best config on it: `eth_sma200`. Configs tried this run: 8.

Raw net Sharpe of each rule before the exposure-matched benchmark (whole sample, in-sample, for context): btc_sma20 1.2, btc_sma50 1.38, btc_sma100 1.27, btc_sma200 1.13, eth_sma20 1.42, eth_sma50 1.34, eth_sma100 1.1, eth_sma200 1.22. Buy and hold: btc 0.96, eth 0.94.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.