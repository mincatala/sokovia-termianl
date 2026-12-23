# H5_commodity_carry · Energy futures roll yield (curve shape) as a carry signal

Run 2026-12-23T20:17:13+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.41 > 0.3; bootstrap p 0.142 > 0.05)

Hypothesis: Backwardated energy futures (front above second contract, annualised roll yield ln(F1/F2)*12 > 0) earn
more than contango ones. Long backwardated / short contango, by commodity (time series) or across them (cross
section), holding the second contract with monthly rolls, earns money net of costs and roll costs out of sample.

Why someone pays for it: Hedging pressure (Keynes-Hicks): producers pay a premium to sell forward when inventories are low and
the curve is backwardated; speculators who take the other side are paid for storage and price risk. Koijen,
Moskowitz, Pedersen and Vrugt (2018) document carry across commodities.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.227025 |
| Return / vol (ann.) | 0.010998 / 0.048446 |
| Max drawdown | -0.145418 |
| Newey-West t | 1.099265 |
| DSR (27 trials) | 0.0 |
| PBO | 0.408 |
| Subperiod Sharpes | [0.706626, 0.101722, -0.031606] |
| Bootstrap p | 0.141858 |
| Placebo p | 0.013289 |
| Holdout | — |

Research sample ends 2023-04-06 22:00:00; best config on it: `n5_ts_thr0.00`. Configs tried this run: 9.

Energy only (EIA settlements end 2024-04-05, so the holdout is Apr 2023 - Apr 2024). Start years: heatoil 1994, natgas 1994, rbob 2005, wti 1985

An earlier run (2026-12-23T20:15:02) is void: its roll detection read big daily moves as contract switches (~80 a year instead of 12), so roll-day returns booked the curve spread as profit (OOS Sharpe 4.6, too good to be true). Fixed with the NYMEX expiry calendar; its 9 trials stay in the DSR, which is why the DSR is 0.00 here.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.