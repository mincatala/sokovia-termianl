# HB4_btc_drift_vol_regime · Capture BTC's drift with risk set by the volatility regime and session sigma bands

Run 2026-12-25T20:45:18+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.914 > 0.05; placebo p 0.392 > 0.05)

Hypothesis: Long-only BTC on Binance 1 h, sized by volatility, beats holding BTC at the same average exposure (timing
skill only) net of costs and funding, out of sample. Configs: (VT24, VT168) exposure = min(2, 50 % / annualised EWMA vol)
with a 24 h or 168 h half-life, rebalanced when the target moves more than 0.25; (REG) exposure 1 except 0 while the
24 h realised vol is above its trailing 1-year 80th percentile (high-vol regime); (BAND) buy the dip inside the
session: exposure 1 from a close below the session VWAP minus 1.5 session sigma (sigma = std of the close's distance to
the session VWAP since 00:00 UTC, at least 4 bars) until the close is back above the VWAP or 24 h pass, only outside
the high-vol regime, else 0.

Why someone pays for it: BTC has had a large positive drift since 2020; volatility clusters and is weakly or negatively related
to the next returns, so scaling down in high vol raises return per unit of risk (Moreira and Muir 2017,
vol-managed portfolios). Who pays: forced sellers in high-vol spikes (liquidations) and impatient sellers in the
session's low tail. H18 found daily trend filters cut risk but add no timing skill; this asks the same of
intraday vol sizing. The benchmark takes away the drift itself, so only better timing of exposure counts.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.846486 |
| Return / vol (ann.) | -0.128709 / 0.152051 |
| Max drawdown | -0.445307 |
| Newey-West t | -1.451213 |
| DSR (4 trials) | 0.00313 |
| PBO | 0.084 |
| Subperiod Sharpes | [-1.577628, -0.877387, 0.075648] |
| Bootstrap p | 0.914086 |
| Placebo p | 0.392027 |
| Holdout | — |

Research sample ends 2025-12-23 23:00:00; best config on it: `VT168`. Configs tried this run: 4.

Long-only, scored against BTC at the strategy's own past average exposure, so the drift itself earns nothing.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.