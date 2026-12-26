# HB10_crypto_gbm_swing · Gradient boosting swing model on six crypto perps: train 2020-2023, test 2024-2026

Run 2026-12-25T21:21:57+00:00 UTC · status **rejected** (DSR 0.84 < 0.95; PBO 0.53 > 0.3; bootstrap p 0.099 > 0.05; placebo p 0.073 > 0.05)

Hypothesis: A gradient-boosting model trained once on 2020-2023 (pooled across BTC, ETH, SOL, XRP, BNB, DOGE perps,
daily) forecasts each coin's next-5-day return well enough that, from January 2024, holding each coin long (LF) or
long/short (LS) when the forecast is above (below) the 5-day cost, sized to 40 % volatility like HB8 and rebalanced
every 5 days, earns a positive return net of costs and funding, measured against its signed past average exposure.
Features per coin and day: returns 1/7/30/90 d, 30-day vol and 7/90 vol ratio, distance to 50/200-day averages,
daily RSI14, drawdown from the 90-day high, 7-day funding sum, BTC's 30-day return, the coin's cross-sectional rank
of 30-day return.

Why someone pays for it: Pau asked for a boosted model with a clean in-sample / out-of-sample split. HB8 shows trend timing is
the strongest swing relationship; a model can add volatility state, funding crowding and relative strength. Prior is
moderate-low: HB2 showed boosting adds noise on hourly data. Fixed split: the model never sees 2024-2026.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.414455 |
| Return / vol (ann.) | 0.201624 / 0.142546 |
| Max drawdown | -0.125127 |
| Newey-West t | 1.362378 |
| DSR (2 trials) | 0.842656 |
| PBO | 0.532 |
| Subperiod Sharpes | [1.902454, 1.54621, 0.787082] |
| Bootstrap p | 0.098901 |
| Placebo p | 0.07309 |
| Holdout | — |

Research sample ends 2025-12-23 00:00:00; best config on it: `LF`. Configs tried this run: 2.

Model trained once on labels ending before 2024-01-01; the gate sees only the 2024-2026 out-of-sample series.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.
## Diagnostics after the gate (25 Dec 2026, 2024-01-01 to 2025-12-23, model unchanged)
- Long/short book: Sharpe 1.19, return 31 %/yr, vol 26 %, max drawdown −24 %.
- Legs: long only 1.34; short only −0.11 (the short leg loses money).
- Per coin: ETH 1.70, BNB 1.53, XRP 1.21, SOL 0.14, BTC 0.04, DOGE −0.26.
- Sign hit rate of the 5-day decisions: 50.5 % (longs 51 %, shorts 50 %); the profit comes from holding longs in an up market and sizing, not from the forecast.
- Costs ×0/×1/×2/×3: Sharpe 1.27/1.19/1.11/1.03. Semesters: 1.17, 1.77, 0.43, 1.23.
- Paper tracker: `research/checks/gbm_paper.py` (frozen model, Hyperliquid data, rebalance every 5 days from 2026-12-26, append-only log outside the repo). On 30 Nov 2026 its Hyperliquid inputs give the same signs as the Binance inputs.
