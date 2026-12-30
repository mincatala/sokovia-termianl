# H39_vol_light · Volatility traffic light: a linear model of SVXY / gold / VIXM returns on VIX state variables picks the asset

Run 2026-12-24T16:40:26+00:00 UTC · status **rejected** (DSR 0.12 < 0.95; PBO 0.65 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.662 > 0.05; placebo p 0.645 > 0.05)

Hypothesis: Pau (video WZ9yQO08ATc, edge board 21-22): per-asset OLS of 1- and 5-day excess returns of SVXY (scaled to
-0.5x before Feb 2018), GLD and VIXM on TS = ln(VIX3M/VIX), VRP = VIX - realised, ln VIX and controls (SPY trend,
real-yield change, release days), estimated on an expanding window, predicts returns out of sample with the signs of
docs/edge-board/22-family-semaforo.md, and a monthly light that holds the asset with the highest predicted return per
unit of risk (or cash) has a positive out-of-sample Sharpe net of costs and beats H33's rule at the same vol target.

Why someone pays for it: Short-vol carry (TS), variance premium (VRP); gold expected zero; long VIX only in forced-flow spikes. Board
priors 5-10 %. Full spec, tests and kill rules in docs/edge-board/22-family-semaforo.md.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.100208 |
| Return / vol (ann.) | -0.011865 / 0.118403 |
| Max drawdown | -0.440479 |
| Newey-West t | -0.255957 |
| DSR (3 trials) | 0.120071 |
| PBO | 0.647 |
| Subperiod Sharpes | [-0.641459, -0.302107, 1.047406] |
| Bootstrap p | 0.662338 |
| Placebo p | 0.644518 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `cfgC`. Configs tried this run: 3.

Model tables: research/findings/_semaforo_model.md. Share of days by light (cash / SVXY / GLD / VIXM): {'A': {'cash': 0.15, 'SVXY': 0.47, 'GLD': 0.16, 'VIXM': 0.08}, 'B': {'cash': 0.1, 'SVXY': 0.51, 'GLD': 0.2, 'VIXM': 0.06}, 'C': {'cash': 0.15, 'SVXY': 0.47, 'GLD': 0.18, 'VIXM': 0.06}}.

Raw results, full sample:

- cfgA: return -0.2%/yr, Sharpe -0.02, max DD -50%, worst day -18.3%, worst week -25.9%, CVaR 1 % -3.4%, skew -6.9, time in 71%; Feb 2018 -28%, Mar 2020 -1%, Aug 2024 -1%, Apr 2025 4%; Sharpe 2019+ 0.00
- cfgB: return 0.2%/yr, Sharpe 0.02, max DD -45%, worst day -18.3%, worst week -25.9%, CVaR 1 % -3.8%, skew -6.4, time in 76%; Feb 2018 -28%, Mar 2020 -11%, Aug 2024 -9%, Apr 2025 4%; Sharpe 2019+ 0.01
- cfgC: return 0.8%/yr, Sharpe 0.08, max DD -44%, worst day -18.3%, worst week -25.9%, CVaR 1 % -3.4%, skew -7.1, time in 71%; Feb 2018 -28%, Mar 2020 -1%, Aug 2024 -1%, Apr 2025 4%; Sharpe 2019+ 0.01
- H33 rule at 10 % vol target (same 1-day skip): return 4.0%/yr, Sharpe 0.34, max DD -27%, worst day -7.3%, worst week -10.4%, CVaR 1 % -3.8%, skew -2.0, time in 93%; Feb 2018 -9%, Mar 2020 -5%, Aug 2024 -9%, Apr 2025 -3%; Sharpe 2019+ 0.02

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.