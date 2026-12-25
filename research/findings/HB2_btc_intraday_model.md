# HB2_btc_intraday_model · BTC intraday forecast model: combine every hourly feature, trade only when the forecast beats costs

Run 2026-12-25T20:33:29+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.34 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.993 > 0.05)

Hypothesis: A model refitted every month on all past data (expanding window, labels purged), using the hourly features
of the 25 Dec scan together (past 1-168 h returns, distance to the 24 h average, position in the 24 h range, taker-buy
imbalance 1/4/24 h, volume shock, realised vol and its ratio, funding, open-interest change 4/24 h, return since
00:00 UTC, hour of day and weekday), forecasts the BTC return over the next H hours better than zero. Going long or
short one unit only when the forecast exceeds 14 bp (a taker round trip), flat otherwise, earns a positive return net
of taker costs and funding after removing the strategy's own past average net exposure times BTC, out of sample.

Why someone pays for it: Each feature alone is small (|IC| 0.01-0.06) and HB1 showed one of them is not tradable; a model may
combine weak, partly independent signals (flow, positioning, volatility state, time) into a forecast that sometimes
clears costs, and trades only then. Who pays: the same impatient takers and liquidations, plus late trend chasers. Prior is
low: the strongest single input already failed and models add selection risk, which the gate counts.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -1.478824 |
| Return / vol (ann.) | -0.328388 / 0.22206 |
| Max drawdown | -0.664693 |
| Newey-West t | -2.466073 |
| DSR (4 trials) | 0.00021 |
| PBO | 0.3375 |
| Subperiod Sharpes | [-2.309714, -0.913515, -0.686633] |
| Bootstrap p | 0.993007 |
| Placebo p | 0.019934 |
| Holdout | — |

Research sample ends 2025-12-23 23:00:00; best config on it: `gbm_H4`. Configs tried this run: 4.

Forecasts are out of sample by construction (monthly refits, purged labels); the gate's walk-forward then picks among the 4 model x horizon configs. Taker execution at the next open; flat when |forecast| < 14 bp.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.