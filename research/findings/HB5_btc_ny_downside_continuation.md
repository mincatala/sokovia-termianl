# HB5_btc_ny_downside_continuation · BTC in the New York session: a large drop from the 09:00 ET open keeps falling into the 16:00 close

Run 2026-12-25T20:49:51+00:00 UTC · status **rejected** (DSR 0.15 < 0.95; PBO 0.79 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.499 > 0.05)

Hypothesis: On weekdays, if at the close of any hourly bar from 10:00 to 13:00 ET BTC is below the open of the 09:00 ET
bar by more than theta sigma (sigma = 168 h hourly vol x sqrt(hours since 09:00)), going short at the next open and
covering at the open of the 16:00 ET bar earns a positive return net of taker costs and funding, out of sample. One
trade per day at most (the first trigger). Variant SYM also goes long on rises of more than theta sigma.

Why someone pays for it: A trader's prior is that NY-session stretches revert. The event study of 25 Dec (Binance 1 h, 2020-26, weekdays,
checkpoints 11-14 ET, return from the next open to 16:00 ET) says the opposite for drops: below -2 sigma the rest of the
session averaged -24 / -11 / -23 bp in 2020-22 / 2023-24 / 2025-26, and -6 / -17 / -18 bp between -2 and -1.5 sigma, while
the middle averaged +5 to +7 bp. Rises above +1.5 sigma kept going in 2020-24 (+9 to +23 bp) and reversed in 2025-26
(-2 to -17 bp). Who pays: dip buyers and leveraged longs who are stopped out or liquidated as US-hours selling
(ETF and equity-correlated de-risking) continues into the close. Vol regime and the direction of the Asia/London move
gave no stable split, so they are not used.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.018318 |
| Return / vol (ann.) | 0.002411 / 0.13159 |
| Max drawdown | -0.216179 |
| Newey-West t | 0.032062 |
| DSR (4 trials) | 0.154483 |
| PBO | 0.7875 |
| Subperiod Sharpes | [-0.013768, -0.112304, 0.194775] |
| Bootstrap p | 0.498501 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 23:00:00; best config on it: `th2.0_down`. Configs tried this run: 4.

Event rule fixed from the 25 Dec NY-session study; entry next open after the trigger, exit at the 16:00 ET open.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.