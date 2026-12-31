# H11_polymarket_blend · Sokovia, recalibrated and pooled with the Polymarket price, beats the price alone

Run 2026-12-24T11:11:21+00:00 UTC · status **rejected** (DSR 0.09 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.681 > 0.05)

Hypothesis: H10 showed the market's bucket prices are better calibrated than Sokovia alone, and Sokovia's spread is too
wide in 2024-26. Two fixes made only from information known at each decision: (1) the spread is the RMSE of the
model's last 24 out-of-sample errors instead of all of them; (2) the probability bet on is a pool of Sokovia and the
market, with the weight w on Sokovia chosen on earlier release days only (expanding, at least 10 days; w = 0 before).
Bet when the pool differs from the price by more than the edge. If Sokovia adds any information the market lacks
(payrolls and core y/y looked close in H10), the pool beats the price net of costs.

Why someone pays for it: Forecast combination (Bates-Granger, Timmermann 2006): a weaker forecaster with partly independent errors still
improves a stronger one. Who pays: bettors who price buckets off headlines rather than claims, ADP and gasoline.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.252232 |
| Return / vol (ann.) | -0.014496 / 0.05747 |
| Max drawdown | -0.062398 |
| Newey-West t | -0.350714 |
| DSR (4 trials) | 0.087388 |
| PBO | 0.257143 |
| Subperiod Sharpes | [-0.925714, 1.511648, 0.0] |
| Bootstrap p | 0.681319 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-13 00:00:00; best config on it: `edge0.05_logit`. Configs tried this run: 4.

Brier on 721 buckets: market 0.0933, Sokovia (all errors) 0.1099, Sokovia (last 24 errors) 0.1093. linear: weight on Sokovia at the last day 0.15, mean 0.12; logit: weight on Sokovia at the last day 0.10, mean 0.10.

$200 simulated over the whole sample (research + holdout):

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `edge0.03_linear` | 72 | 26% | 132 | -34% |
| `edge0.03_logit` | 38 | 42% | 168 | -17% |
| `edge0.05_linear` | 34 | 32% | 147 | -27% |
| `edge0.05_logit` | 17 | 41% | 178 | -12% |

The table covers the holdout too, so the holdout is spent once read. No placebo for these rules (they have no signal series to shift); the other checks apply. Prices are the last traded 12-hour price, not an executable quote.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.