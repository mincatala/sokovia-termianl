# H32_vol_managed_spx · Size the S&P by forecast variance: less exposure when the VIX-based model expects more volatility

Run 2026-12-24T14:53:06+00:00 UTC · status **rejected** (DSR 0.14 < 0.95; PBO 0.66 > 0.3; OOS Sharpe <= 0; bootstrap p 0.484 > 0.05; placebo p 0.980 > 0.05)

Hypothesis: Uses the relationship validated in edge board 19 (F1: VIX added to a log-HAR forecasts SPY's next-5-day variance,
QLIKE −20 % in both halves). Each Friday, exposure to SPY = target variance / forecast variance, capped, where the
target is the expanding median of past forecasts (so average exposure is near 1). Held through the next week.
The volatility-managed SPY beats SPY held at the same average exposure, net of costs, out of sample.

Why someone pays for it: Moreira and Muir (2017): volatility moves much more than expected returns, so cutting exposure when forecast
variance is high raises the Sharpe ratio. Payer: none in the strict sense; it is a risk-timing rule. Its known
weakness (Cederburg et al. 2020): it often fails out of sample once leverage costs and look-ahead in the target
are removed, which is exactly what the gate checks here.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.004275 |
| Return / vol (ann.) | -0.000544 / 0.127234 |
| Max drawdown | -0.438119 |
| Newey-West t | -0.022876 |
| DSR (4 trials) | 0.142061 |
| PBO | 0.6565 |
| Subperiod Sharpes | [0.030376, 0.449785, -0.359715] |
| Bootstrap p | 0.483516 |
| Placebo p | 0.980066 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `har_vix_cap1.5`. Configs tried this run: 4.

Raw net metrics: har_vix_cap1.5: Sharpe 0.49, vol 14%, max DD -55%, avg exposure 0.87; har_vix_cap2.0: Sharpe 0.49, vol 16%, max DD -56%, avg exposure 0.87; vix_only_cap1.5: Sharpe 0.64, vol 13%, max DD -42%, avg exposure 0.97; vix_only_cap2.0: Sharpe 0.62, vol 14%, max DD -42%, avg exposure 0.97. SPY held: Sharpe 0.64, vol 19%, max DD -55%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.