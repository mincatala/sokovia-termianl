# Desk · SPY variance forecasts: GARCH family (arch) vs HAR

Run 2027-01-01 · SPY adjusted closes (Yahoo), daily squared returns · test 2005-01-03 on, models scored every 5th session, re-estimated every ~21 sessions on data known at the forecast date · loss QLIKE (lower is better) · Diebold-Mariano against HAR with Newey-West lags = horizon / 5.

## 5 sessions ahead

| Model | QLIKE mean | vs HAR | DM t | p | QLIKE 2020+ | MZ R² (log) |
|---|---|---|---|---|---|---|
| HAR | 0.4560 | +0.0% | nan | nan | 0.4464 | 0.425 |
| HAR+VIX | 0.3597 | -21.1% | -6.18 | 0.000 | 0.3672 | 0.542 |
| GARCH-t | 0.4343 | -4.8% | -3.00 | 0.003 | 0.4276 | 0.447 |
| GJR-t | 0.4020 | -11.9% | -3.63 | 0.000 | 0.3978 | 0.502 |
| EGARCH-t | 0.4100 | -10.1% | -2.19 | 0.028 | 0.4089 | 0.508 |

## 22 sessions ahead

| Model | QLIKE mean | vs HAR | DM t | p | QLIKE 2020+ | MZ R² (log) |
|---|---|---|---|---|---|---|
| HAR | 0.3685 | +0.0% | nan | nan | 0.4295 | 0.417 |
| HAR+VIX | 0.3411 | -7.4% | -1.35 | 0.178 | 0.4423 | 0.525 |
| GARCH-t | 0.3593 | -2.5% | -1.03 | 0.302 | 0.4299 | 0.446 |
| GJR-t | 0.3501 | -5.0% | -1.22 | 0.223 | 0.4166 | 0.464 |
| EGARCH-t | 0.3801 | +3.1% | 0.47 | 0.636 | 0.4535 | 0.450 |

Best by QLIKE: 5d HAR+VIX, 22d HAR+VIX. This is a forecast test (F1 family, edge board 19), not a trading rule; the terminal's vol models change only if the winner beats HAR + VIX with DM p < 0.05.

Not investment advice.
