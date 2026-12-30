# HB1_btc_intraday_reversal · BTC intraday reversal: lean against the last hours' move, as a taker or as a maker

Run 2026-12-25T20:25:20+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.645 > 0.05; placebo p 0.485 > 0.05)

Hypothesis: On the Binance BTCUSDT perpetual, hourly, the return of the last L hours (scaled by its own past volatility)
predicts the next hours with the opposite sign. Holding -clip(z, -2, 2)/2 of capital (z = L-hour return / (168-hour
hourly vol x sqrt L)), changed only when the target moves by more than 0.25, beats zero net of fees and funding after
removing the strategy's own past average net exposure times BTC (no credit for drift), out of sample.

Why someone pays for it: Scan of 25 Dec 2026 (Binance 1 h 2020-2026, 20 features): the strongest and most stable relationship is
short-term reversal. Spearman IC of the past 1-8 h return with the next hour is -0.04 to -0.06 in 2020-22, 2023-26 and the
last 3 years alike; the same holds for distance to the 24 h average, position in the 24 h range and the last hour's
taker-buy imbalance. Who pays: impatient takers and liquidations that push the price further than news justifies; the
reverter is paid for supplying liquidity over hours, like a slow market maker. The edge per hour is a few bp, so
execution decides: as a taker it must beat ~7 bp a side; as a maker it pays ~2 bp but only fills when the price trades
through the quote (adverse selection included).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.157747 |
| Return / vol (ann.) | -0.043382 / 0.275009 |
| Max drawdown | -0.545145 |
| Newey-West t | -0.298481 |
| DSR (4 trials) | 0.004774 |
| PBO | 0.0275 |
| Subperiod Sharpes | [-0.964223, -0.203795, 0.918383] |
| Bootstrap p | 0.645355 |
| Placebo p | 0.48505 |
| Holdout | — |

Research sample ends 2025-12-23 23:00:00; best config on it: `L24_maker`. Configs tried this run: 4.

Binance BTCUSDT perp 1 h, 2020-2026. Maker fills need the bar to trade strictly through the quote, so unfilled orders and adverse selection are in the result. Funding paid at each settlement.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.