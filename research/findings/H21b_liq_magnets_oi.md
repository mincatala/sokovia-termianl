# H21b_liq_magnets_oi · BTC toward liquidation magnets (open-interest model of the Charts heatmap)

Run 2026-12-24T11:53:35+00:00 UTC · status **rejected** (DSR 0.02 < 0.95; fewer than 2 of 3 subperiods positive; bootstrap p 0.395 > 0.05; placebo p 0.116 > 0.05)

Hypothesis: Same trade as H21 (go toward the side with more estimated liquidations inside ±d %, exit at the
biggest cluster or after H hours; d = 1 / 3 %, R = 2 / 4, H = 6 / 24 h, 8 configs), but the map is built as the
terminal builds it when the engine has open interest: each hour's increase in Binance BTCUSDT open interest (USD) is
split long/short 50/50 tilted by that hour's taker flow (0.5 + 0.3 x (buy - sell) / (buy + sell)), spread over
leverage 5-100x at the hour's typical price ± 1/leverage, removed once traded through or after 30 days; an hour where
open interest falls shrinks every open level pro rata.

Why someone pays for it: As H21. Open interest says how much leverage was actually added, so the map should be closer to the
real resting liquidations than the volume model.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.133601 |
| Return / vol (ann.) | 0.061648 / 0.461437 |
| Max drawdown | -0.71346 |
| Newey-West t | 0.242961 |
| DSR (8 trials) | 0.024071 |
| PBO | 0.1145 |
| Subperiod Sharpes | [-0.073388, -0.37194, 0.907672] |
| Bootstrap p | 0.394605 |
| Placebo p | 0.116279 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `d3_R2_H24`. Configs tried this run: 8.

Open-interest model on Binance BTCUSDT perp since Sep 2020 (first 30 days only build the map). ±1 %: rank IC of the log fuel ratio with forward returns 1h -0.055 (t -12.92, n 54599); 6h -0.021 (t -1.97, n 9099); 24h -0.018 (t -0.86, n 2274); beyond 2x the next 6 h go toward the bigger side 47.3% of the time; a long signal's target is reached within 6 h 49.1% of the time. ±3 %: rank IC of the log fuel ratio with forward returns 1h -0.051 (t -11.92, n 54599); 6h -0.041 (t -3.91, n 9099); 24h -0.041 (t -1.98, n 2274); beyond 2x the next 6 h go toward the bigger side 46.5% of the time; a long signal's target is reached within 6 h 19.5% of the time. Exposure, position changes, gross and costs a year per config: d1_R2_H6 (0.894, 8126, -0.168, 1.223); d1_R2_H24 (0.957, 3230, -0.038, 0.479); d1_R4_H6 (0.773, 9478, 0.105, 1.271); d1_R4_H24 (0.905, 4111, 0.039, 0.548); d3_R2_H6 (0.825, 5341, 0.059, 0.704); d3_R2_H24 (0.934, 2006, 0.117, 0.286); d3_R4_H6 (0.5, 5568, -0.047, 0.661); d3_R4_H24 (0.716, 2598, -0.114, 0.319).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.