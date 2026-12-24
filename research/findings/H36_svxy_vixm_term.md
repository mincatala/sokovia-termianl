# H36_svxy_vixm_term · Term-structure spread in spot VIX ETPs: long SVXY (short front futures) + long VIXM (long months 4-7)

Run 2026-12-24T15:17:46+00:00 UTC · status **rejected** (DSR 0.55 < 0.95; PBO 0.58 > 0.3; bootstrap p 0.128 > 0.05)

Hypothesis: Pau: look for edge in other VIX ETPs. Roll decay is steepest at the front of the VIX futures curve and flatter at
months 4-7, while mid-term futures still rise in a spike (VIXM +22 % in Feb 2018, +132 % in Mar 2020). A long-only spot
pair, SVXY plus VIXM at h = 0.5 or 1.0 units per unit of SVXY, rebalanced daily, the whole scaled to a 15 % volatility
target with total weight capped at 1, in two arms both legs to zero when VIX >= VIX3M at the previous close. Net of
costs it has a positive out-of-sample Sharpe and a smaller max drawdown than SVXY alone.

Why someone pays for it: Roll-yield gap between front and mid-term VIX futures (term-structure carry), paid by front-month hedgers; the
mid-term leg is a convex-ish crash hedge that loses less carry than VXX. Seen before registering (descriptive, full
sample): VIXM -18 %/yr, SVXY +9.7 %/yr, SVXY+0.25 VIXM 11.4 %/yr with max DD -84 %; correlation -0.79. Vol target and
curve exit come from H33/H35 (the DSR counts those trials).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.412074 |
| Return / vol (ann.) | 0.060744 / 0.147411 |
| Max drawdown | -0.412395 |
| Newey-West t | 1.051256 |
| DSR (4 trials) | 0.554597 |
| PBO | 0.5845 |
| Subperiod Sharpes | [-0.410393, 1.00397, 1.153504] |
| Bootstrap p | 0.127872 |
| Placebo p | 0.046512 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `h50_curve`. Configs tried this run: 4.

Raw (absolute) results and tails, full sample since 2011:

- h50: return 8.0%/yr, Sharpe 0.50, max DD -41%, worst day -20.2%, worst week -29.0%, CVaR 1 % -5.0%, skew -3.8, time in 98%; Feb 2018 -32%, Mar 2020 -20%, Aug 2024 -6%, Apr 2025 -7%
- h50_curve: return 8.4%/yr, Sharpe 0.63, max DD -20%, worst day -8.0%, worst week -9.1%, CVaR 1 % -4.1%, skew -1.7, time in 92%; Feb 2018 -5%, Mar 2020 -7%, Aug 2024 -2%, Apr 2025 1%
- h100: return 5.5%/yr, Sharpe 0.41, max DD -40%, worst day -26.9%, worst week -33.8%, CVaR 1 % -4.2%, skew -9.4, time in 98%; Feb 2018 -36%, Mar 2020 -1%, Aug 2024 -2%, Apr 2025 -1%
- h100_curve: return 5.5%/yr, Sharpe 0.53, max DD -19%, worst day -6.6%, worst week -7.1%, CVaR 1 % -3.3%, skew -1.7, time in 92%; Feb 2018 -4%, Mar 2020 -4%, Aug 2024 -2%, Apr 2025 0%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.