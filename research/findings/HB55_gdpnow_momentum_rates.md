# HB55_gdpnow_momentum_rates · GDPNow momentum: when the Atlanta Fed nowcast rises, Treasury yields keep rising over the next days

Run 2026-12-26T09:54:00+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; PBO 0.41 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.902 > 0.05; placebo p 0.817 > 0.05)

Hypothesis: GDPNow aggregates dozens of small data releases into one growth estimate in real time. Each release on its own
looks small, and rates investors with limited attention underreact to the cumulative change, so the information diffuses
into yields with a lag. Hold 2y or 10y duration against the sign of the change in GDPNow (same quarter) over the last 10 or
20 trading days: short duration after the nowcast rose, long after it fell.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.434343 |
| Return / vol (ann.) | -0.029456 / 0.067818 |
| Max drawdown | -0.225821 |
| Newey-West t | -1.192486 |
| DSR (4 trials) | 0.014016 |
| PBO | 0.408 |
| Subperiod Sharpes | [-0.692087, -0.28699, -0.385064] |
| Bootstrap p | 0.902098 |
| Placebo p | 0.817276 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `10y_L10`. Configs tried this run: 4.

GDPNow real-time archive; duration against the sign of the nowcast change over L days.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.