# H35_svxy_spot_lowdd · Short-vol premium in spot ETFs only, sized for a small drawdown

Run 2026-12-24T15:09:33+00:00 UTC · status **rejected** (DSR 0.42 < 0.95; PBO 0.70 > 0.3; bootstrap p 0.188 > 0.05; placebo p 0.076 > 0.05)

Hypothesis: Pau: trade the VIX premium with spot ETFs only (no options, futures or margin) and keep the maximum drawdown small.
Portfolio of SVXY plus, in two arms, IEF and GLD as crash diversifiers, weights by inverse 63-day volatility, the whole
portfolio scaled to a volatility target of 10 % or 15 % a year with total weight capped at 1 (no leverage). SVXY goes to
zero when VIX >= VIX3M at the previous close (H33's exit). Net of costs it has a positive out-of-sample Sharpe and a
maximum drawdown below 20 %.

Why someone pays for it: Same payer as H27/H33 (crash-insurance buyers). A long VXX hedge is not tested: VXX and SVXY both reset daily on the
same futures index, so a VXX leg only cuts the net short exposure, the same as a smaller SVXY weight. Bonds and gold
rallied in most equity crashes since 2008 (not in Feb 2018). Exit rule and sizing come from H33, chosen after seeing
it: the DSR counts those trials. Pau's view that institutions cannot use SVXY is not the mechanism tested here.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.293764 |
| Return / vol (ann.) | 0.027541 / 0.093751 |
| Max drawdown | -0.222404 |
| Newey-West t | 0.884174 |
| DSR (4 trials) | 0.423923 |
| PBO | 0.704 |
| Subperiod Sharpes | [-0.060601, 0.239288, 0.677394] |
| Bootstrap p | 0.187812 |
| Placebo p | 0.076412 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `tv15_ief_gld`. Configs tried this run: 4.

Raw (absolute) results and tails, full sample since 2012:

- tv10_svxy: return 6.3%/yr, Sharpe 0.62, max DD -18%, worst day -6.8%, worst week -6.6%, CVaR 1 % -3.1%, skew -1.6, time in 92%; Feb 2018 -3%, Mar 2020 -5%, Aug 2024 -3%, Apr 2025 0%
- tv10_ief_gld: return 4.9%/yr, Sharpe 0.70, max DD -16%, worst day -2.7%, worst week -4.3%, CVaR 1 % -1.6%, skew -0.3, time in 98%; Feb 2018 -2%, Mar 2020 3%, Aug 2024 1%, Apr 2025 3%
- tv15_svxy: return 9.2%/yr, Sharpe 0.60, max DD -26%, worst day -10.2%, worst week -9.8%, CVaR 1 % -4.7%, skew -1.7, time in 92%; Feb 2018 -4%, Mar 2020 -7%, Aug 2024 -5%, Apr 2025 1%
- tv15_ief_gld: return 5.1%/yr, Sharpe 0.72, max DD -17%, worst day -2.7%, worst week -4.3%, CVaR 1 % -1.6%, skew -0.3, time in 98%; Feb 2018 -2%, Mar 2020 3%, Aug 2024 2%, Apr 2025 3%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.