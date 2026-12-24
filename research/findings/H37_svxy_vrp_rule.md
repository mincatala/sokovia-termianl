# H37_svxy_vrp_rule · The video's VRP rule traded with SVXY: hold when VIX exceeds the forecast of realised volatility

Run 2026-12-24T16:12:27+00:00 UTC · status **rejected** (DSR 0.06 < 0.95; PBO 0.78 > 0.3; bootstrap p 0.521 > 0.05; placebo p 0.183 > 0.05)

Hypothesis: Pau: apply the Quant Guild rule (sell volatility when implied exceeds the forecast of realised) by buying SVXY
instead of selling options. Each day at the close, forecast SPY's realised volatility over the next 21 trading days with
a HAR model (daily, weekly, monthly realised variance; OLS on an expanding window, refit every month end using only
targets already complete). Expected premium = VIX - forecast (vol points). Hold SVXY the next day when it is above
thr = 0, 3 or 6 points, else cash; sizing either full weight or H33's 35 % vol target. Net of costs it has a positive
out-of-sample Sharpe (absolute, benchmark zero).

Why someone pays for it: H27 tested this as timing over always-short (excess return) with a fixed/expanding/rolling mean of realised vol;
here the forecast is the HAR of F1 (valid relationship: VIX and HAR forecast realised variance) and the test is the
absolute strategy Pau would run. Vol target from H33, chosen after seeing it: the DSR counts those trials.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.022098 |
| Return / vol (ann.) | 0.009929 / 0.44933 |
| Max drawdown | -0.923487 |
| Newey-West t | 0.056428 |
| DSR (12 trials) | 0.056441 |
| PBO | 0.7755 |
| Subperiod Sharpes | [-0.690455, 0.968353, 0.43977] |
| Bootstrap p | 0.521479 |
| Placebo p | 0.182724 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `thr0_full`. Configs tried this run: 6.

HAR forecast vs realised next 21 days (SPY, 7964 days): mean forecast 17.1, realised 16.3, VIX 19.9; VIX - forecast > 0 on 73% of days. Share of SVXY days with gap > 0 / 3 / 6: 63% / 25% / 9%.

Raw (absolute) results and tails, full sample:

- thr0_full: return 25.7%/yr, Sharpe 0.53, max DD -92%, worst day -83.0%, worst week -89.7%, CVaR 1 % -15.5%, skew -6.4, time in 63%; Feb 2018 -89%, Mar 2020 -40%, Aug 2024 -13%, Apr 2025 -9%
- thr0_tv35: return 16.1%/yr, Sharpe 0.52, max DD -55%, worst day -23.7%, worst week -38.4%, CVaR 1 % -10.0%, skew -2.1, time in 63%; Feb 2018 -43%, Mar 2020 -30%, Aug 2024 -16%, Apr 2025 -8%
- thr3_full: return 11.5%/yr, Sharpe 0.31, max DD -93%, worst day -83.0%, worst week -84.9%, CVaR 1 % -12.7%, skew -13.0, time in 25%; Feb 2018 -85%, Mar 2020 -17%, Aug 2024 -8%, Apr 2025 -9%
- thr3_tv35: return 9.1%/yr, Sharpe 0.42, max DD -52%, worst day -23.7%, worst week -24.4%, CVaR 1 % -7.8%, skew -3.1, time in 24%; Feb 2018 -24%, Mar 2020 -12%, Aug 2024 -9%, Apr 2025 -8%
- thr6_full: return 6.8%/yr, Sharpe 0.24, max DD -84%, worst day -83.0%, worst week -83.0%, CVaR 1 % -8.4%, skew -27.7, time in 9%; Feb 2018 -83%, Mar 2020 5%, Aug 2024 14%, Apr 2025 3%
- thr6_tv35: return 4.8%/yr, Sharpe 0.34, max DD -28%, worst day -23.7%, worst week -23.7%, CVaR 1 % -5.2%, skew -6.7, time in 9%; Feb 2018 -24%, Mar 2020 2%, Aug 2024 5%, Apr 2025 2%
- SVXY held: return 29.9%/yr, Sharpe 0.55, max DD -95%, worst day -83.0%, worst week -89.7%, CVaR 1 % -16.8%, skew -4.7, time in 100%; Feb 2018 -90%, Mar 2020 -55%, Aug 2024 -8%, Apr 2025 -17%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.