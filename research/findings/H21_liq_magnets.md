# H21_liq_magnets · BTC toward liquidation magnets (volume model of the Charts heatmap)

Run 2026-12-24T11:53:09+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.707 > 0.05; placebo p 0.219 > 0.05)

Hypothesis: Rebuild, point in time, the Liquidation Fuel estimate of Charts (v51): every hour's volume opens
positions split 50/50 long/short over leverage 5-100x (weights 12/28/30/18/12 %), placed at the bar's typical price
± 1/leverage (minus 0.5 % maintenance), each removed once price trades through it, and dropped after 30 days. When the
estimated short liquidations within ±d % above price outweigh the long liquidations below by a ratio R (or the
reverse), go with the side that has more fuel, toward the biggest cluster inside ±d %: exit when price reaches that
cluster or after H hours. The trade earns a positive return net of costs and funding, out of sample.
Grid: d = 1 / 3 %, R = 2 / 4, H = 6 / 24 h (8 configs).

Why someone pays for it: Liquidations are forced market orders: when price nears a dense cluster of stops and liquidation
prices, crossing it triggers more forced buying (shorts) or selling (longs), which pushes price further. Market
makers and informed traders hunt those levels; the forced sellers pay for it. Against it: everybody sees the same
heatmaps, and the estimate is a model, not the venues' real books.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.293259 |
| Return / vol (ann.) | -0.143017 / 0.487683 |
| Max drawdown | -0.714307 |
| Newey-West t | -0.544716 |
| DSR (8 trials) | 0.008233 |
| PBO | 0.1095 |
| Subperiod Sharpes | [-1.008548, 0.43284, -0.240145] |
| Bootstrap p | 0.707293 |
| Placebo p | 0.219269 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `d3_R2_H24`. Configs tried this run: 8.

Volume model on Binance BTCUSDT perp 1 h since 2020 (first 30 days only build the map). ±1 %: rank IC of the log fuel ratio with forward returns 1h -0.070 (t -17.26, n 60455); 6h -0.026 (t -2.63, n 10075); 24h -0.020 (t -1.00, n 2518); beyond 2x the next 6 h go toward the bigger side 47.0% of the time; a long signal's target is reached within 6 h 46.3% of the time. ±3 %: rank IC of the log fuel ratio with forward returns 1h -0.048 (t -11.94, n 60455); 6h -0.036 (t -3.61, n 10075); 24h -0.053 (t -2.67, n 2518); beyond 2x the next 6 h go toward the bigger side 47.0% of the time; a long signal's target is reached within 6 h 17.2% of the time. Exposure, position changes, gross and costs a year per config: d1_R2_H6 (0.921, 8259, -0.084, 1.145); d1_R2_H24 (0.967, 3274, -0.168, 0.437); d1_R4_H6 (0.779, 10393, 0.139, 1.204); d1_R4_H24 (0.899, 4459, 0.169, 0.502); d3_R2_H6 (0.902, 4846, 0.095, 0.604); d3_R2_H24 (0.968, 1772, 0.062, 0.242); d3_R4_H6 (0.681, 6093, 0.266, 0.662); d3_R4_H24 (0.844, 2541, -0.032, 0.295).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.