# H38_svxy_vix_calls · SVXY held with a monthly budget of OTM VIX calls (60-90 days) as a convex hedge

Run 2026-12-24T16:18:06+00:00 UTC · status **rejected** (DSR 0.22 < 0.95; PBO 0.35 > 0.3; bootstrap p 0.463 > 0.05)

Hypothesis: Pau: hold SVXY and spend a small slice of capital on out-of-the-money VIX calls 60-90 days out, rolled. Every
month (first trading day) sell the calls held and buy new 75-day calls with b = 0.5 % or 1 % of equity, strike K = 1.3x
or 1.8x the forward; the rest is SVXY. Net of option spreads and ETF costs it has a positive out-of-sample Sharpe and a
much smaller max drawdown than SVXY held.

Why someone pays for it: Convex hedge against the jump-from-calm days that no signal catches (H33/H34). WARNING, model prices: we have no
VIX option prices. Calls are priced with Black-76 on a forward F(T) = VIX3M + (VIX - VIX3M) exp(-T/45) (spot VIX at
expiry, VIX3M for long tenors), implied vol = VVIX x (30/T)^0.25 with skew +0.4 x ln(K/F), and 10 % of premium
round-trip spread (5 % each side). Real VIX futures moved less than our forward in some spikes and real skew varies,
so results are an approximation; a promotion would need real option data (Cboe DataShop or OptionMetrics).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.085947 |
| Return / vol (ann.) | 0.03537 / 0.41153 |
| Max drawdown | -0.914668 |
| Newey-West t | 0.212882 |
| DSR (4 trials) | 0.218649 |
| PBO | 0.353 |
| Subperiod Sharpes | [-0.603853, 0.890605, 0.720176] |
| Bootstrap p | 0.462537 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `b10pm_k1.8`. Configs tried this run: 4.

MODEL PRICES (no VIX option data): Black-76 on F(T) = VIX3M + (VIX - VIX3M) exp(-T/45), IV = VVIX (30/T)^0.25 + 0.4 ln(K/F), 5 % of premium each side. Sample 75-day call prices: 2015-06-01: VIX 14.0, F 15.1, K 19.7, call 0.65; 2017-11-01: VIX 10.2, F 12.1, K 15.8, call 0.68; 2018-02-01: VIX 13.5, F 14.5, K 18.8, call 1.11; 2020-03-02: VIX 33.4, F 28.8, K 37.4, call 2.88; 2024-08-01: VIX 18.6, F 19.0, K 24.7, call 1.64.

Raw (absolute) results and tails, full sample:

- b5pm_k1.3: return 28.8%/yr, Sharpe 0.58, max DD -93%, worst day -78.9%, worst week -85.4%, CVaR 1 % -14.8%, skew -5.0, time in 100%; Feb 2018 -88%, Mar 2020 -51%, Aug 2024 -8%, Apr 2025 -17%
- b5pm_k1.8: return 28.4%/yr, Sharpe 0.58, max DD -93%, worst day -77.8%, worst week -83.6%, CVaR 1 % -14.4%, skew -5.0, time in 100%; Feb 2018 -88%, Mar 2020 -51%, Aug 2024 -8%, Apr 2025 -17%
- b10pm_k1.3: return 28.2%/yr, Sharpe 0.60, max DD -91%, worst day -75.4%, worst week -81.2%, CVaR 1 % -13.7%, skew -5.1, time in 100%; Feb 2018 -87%, Mar 2020 -48%, Aug 2024 -8%, Apr 2025 -17%
- b10pm_k1.8: return 28.0%/yr, Sharpe 0.60, max DD -91%, worst day -73.7%, worst week -77.7%, CVaR 1 % -13.5%, skew -4.7, time in 100%; Feb 2018 -87%, Mar 2020 -46%, Aug 2024 -8%, Apr 2025 -17%
- SVXY held (same loop, b = 0): return 30.4%/yr, Sharpe 0.55, max DD -95%, worst day -83.0%, worst week -89.7%, CVaR 1 % -16.8%, skew -4.7, time in 100%; Feb 2018 -90%, Mar 2020 -55%, Aug 2024 -8%, Apr 2025 -17%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.