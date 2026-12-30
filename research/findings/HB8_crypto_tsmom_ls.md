# HB8_crypto_tsmom_ls · Time-series momentum on six crypto perps, long-short, volatility scaled

Run 2026-12-25T21:04:05+00:00 UTC · status **rejected** (DSR 0.88 < 0.95)

Hypothesis: Each of BTC, ETH, SOL, XRP, BNB, DOGE perps (Binance) is held long when its own L-day return is positive
and short (or flat) when negative, sized to 40 % annualised volatility (60-day realised, capped at 2x), equal risk
across coins, rebalanced every 5 days, using the close of D to trade at the close of D+1. Net of costs and funding,
each coin measured against its own signed past average exposure (timing skill only), the portfolio has a positive
return out of sample.

Why someone pays for it: Daily scan of 25 Dec: the 30-day return has a positive IC with the next 20 days in every period for BTC
(0.09 / 0.12 / 0.10) and ETH (0.10 / 0.15 / 0.17), 2014-2026, the most stable relationship found. H18 tested long/flat MA
filters on BTC/ETH against exposure-matched holding and found little timing skill; this version is long-short, vol
scaled and spread over more coins, as in the time-series momentum literature (Moskowitz, Ooi, Pedersen 2012; Liu and
Tsyvinski 2021 for crypto). Who pays: late, slow capital that chases trends after they start (retail waves, funds), and
forced sellers in drawdowns.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.209365 |
| Return / vol (ann.) | 0.198682 / 0.164287 |
| Max drawdown | -0.128349 |
| Newey-West t | 2.17223 |
| DSR (4 trials) | 0.883765 |
| PBO | 0.0325 |
| Subperiod Sharpes | [0.305114, 1.723201, 1.391328] |
| Bootstrap p | 0.023976 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 00:00:00; best config on it: `L30_LF`. Configs tried this run: 4.

Six Binance perps, equal risk; signals at the daily close, traded at the next close; funding included.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.