# H14_polymarket_longshot · Long-shot buckets on Polymarket macro markets are overpriced

Run 2026-12-24T11:11:22+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.97 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.978 > 0.05)

Hypothesis: The favourite-longshot bias (betting markets overprice small probabilities): buying No on every bucket whose Yes
price is below a threshold, a day before the release, earns money net of costs.

Why someone pays for it: Bettors like lottery-ticket payoffs (Thaler & Ziemba 1988; Snowberg & Wolfers 2010). Disclosed: H10 already showed
that Yes bets near 8.6 % won 8.6 %, so the prior is weak.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -1.298692 |
| Return / vol (ann.) | -0.043418 / 0.033432 |
| Max drawdown | -0.05038 |
| Newey-West t | -1.957092 |
| DSR (3 trials) | 0.000484 |
| PBO | 0.971429 |
| Subperiod Sharpes | [-2.218556, -1.267715, 4.905771] |
| Bootstrap p | 0.978022 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-13 00:00:00; best config on it: `thr0.15`. Configs tried this run: 3.

Calibration of the price: Yes price 0.00-0.05: n 334, mean price 0.013, won 0.015; Yes price 0.05-0.10: n 95, mean price 0.069, won 0.074; Yes price 0.10-0.15: n 48, mean price 0.123, won 0.125; Yes price 0.15-0.30: n 134, mean price 0.220, won 0.179; Yes price 0.30-0.60: n 143, mean price 0.401, won 0.371; Yes price 0.60-1.01: n 23, mean price 0.777, won 0.870.

$200 simulated over the whole sample (research + holdout):

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `thr0.05` | 90 | 97% | 193 | -5% |
| `thr0.10` | 185 | 95% | 182 | -9% |
| `thr0.15` | 233 | 93% | 177 | -12% |

The table covers the holdout too, so the holdout is spent once read. No placebo for these rules (they have no signal series to shift); the other checks apply. Prices are the last traded 12-hour price, not an executable quote.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.