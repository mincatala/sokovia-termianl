# H40_vol_light_rules · Volatility traffic light as the video builds it: classify the vol regime, hold one asset per regime

Run 2026-12-24T16:48:42+00:00 UTC · status **rejected** (DSR 0.71 < 0.95; bootstrap p 0.076 > 0.05; placebo p 0.060 > 0.05)

Hypothesis: Pau: replicate the video's mechanics (WZ9yQO08ATc), not a return regression. Each day a volatility metric is
ranked against its own history (expanding percentile, point in time). Lowest 60 % of readings → SVXY; next 37.35 % →
gold (GLD); top 2.65 % → long mid-term VIX futures (VIXM; VXZ is the video's product but only exists from 2018, so it
is reported as a check). The split is the video's. Metric: VIX level, or the VIX term ratio VIX/VIX3M. Execution: at
the close of the signal day (as a decision taken with live values at ~15:55) or at the next close (conservative).
Net of costs it has a positive out-of-sample Sharpe and a smaller max drawdown than SVXY held.

Why someone pays for it: The video's claims: SVXY filtered to the best 60 % of stable days ~14 %/yr with max DD -31.8 %; VXZ on 2.65 % of
days; gold on 37 %. The metric is proprietary; VIX level and term ratio are the two public candidates. The split is
taken from the video (fitted by them, not by us).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.553875 |
| Return / vol (ann.) | 0.183803 / 0.331849 |
| Max drawdown | -0.571837 |
| Newey-West t | 1.417494 |
| DSR (4 trials) | 0.706239 |
| PBO | 0.181 |
| Subperiod Sharpes | [0.943979, -0.012668, 0.606765] |
| Bootstrap p | 0.075924 |
| Placebo p | 0.059801 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `ratio_close`. Configs tried this run: 4.

Raw results and tails, full sample since 2011 (VIXM for the long-vol leg):

- vix_close: return 18.5%/yr, Sharpe 0.43, max DD -65%, worst day -32.0%, worst week -33.1%, CVaR 1 % -12.8%, skew -1.3, time in 100%; Feb 2018 -40%, Mar 2020 30%, Aug 2024 -9%, Apr 2025 -7%
- vix_next: return 15.1%/yr, Sharpe 0.31, max DD -95%, worst day -83.0%, worst week -88.5%, CVaR 1 % -14.7%, skew -6.3, time in 100%; Feb 2018 -91%, Mar 2020 15%, Aug 2024 -31%, Apr 2025 0%
- ratio_close: return 29.6%/yr, Sharpe 0.73, max DD -55%, worst day -19.2%, worst week -24.0%, CVaR 1 % -11.8%, skew -0.8, time in 100%; Feb 2018 -8%, Mar 2020 164%, Aug 2024 -9%, Apr 2025 -1%
- ratio_next: return 26.0%/yr, Sharpe 0.63, max DD -62%, worst day -32.0%, worst week -28.7%, CVaR 1 % -12.2%, skew -1.3, time in 100%; Feb 2018 -42%, Mar 2020 93%, Aug 2024 2%, Apr 2025 -2%
- SVXY held: return 29.9%/yr, Sharpe 0.55, max DD -95%, worst day -83.0%, worst week -89.7%, CVaR 1 % -16.8%, skew -4.7, time in 100%; Feb 2018 -90%, Mar 2020 -55%, Aug 2024 -8%, Apr 2025 -17%

Each leg alone (rest of the time in cash), same-close execution:

  - vix · SVXY only in its state (72% of days): return 13.2%/yr, Sharpe 0.33, max DD -78%, worst day -32.0%, worst week -32.0%, CVaR 1 % -12.6%, skew -1.8, time in 73%; Feb 2018 -41%, Mar 2020 -14%, Aug 2024 -10%, Apr 2025 0%
  - vix · GLD only in its state (26% of days): return 3.1%/yr, Sharpe 0.32, max DD -21%, worst day -5.4%, worst week -10.3%, CVaR 1 % -3.0%, skew -0.3, time in 26%; Feb 2018 1%, Mar 2020 4%, Aug 2024 1%, Apr 2025 2%
  - vix · VIXM only in its state (1% of days): return 2.3%/yr, Sharpe 0.20, max DD -32%, worst day -14.0%, worst week -11.8%, CVaR 1 % -0.0%, skew 10.0, time in 1%; Feb 2018 0%, Mar 2020 45%, Aug 2024 0%, Apr 2025 -8%
  - ratio · SVXY only in its state (74% of days): return 19.0%/yr, Sharpe 0.51, max DD -59%, worst day -19.2%, worst week -24.0%, CVaR 1 % -11.6%, skew -1.4, time in 74%; Feb 2018 -11%, Mar 2020 -2%, Aug 2024 3%, Apr 2025 0%
  - ratio · GLD only in its state (25% of days): return 4.6%/yr, Sharpe 0.51, max DD -22%, worst day -4.5%, worst week -10.3%, CVaR 1 % -2.8%, skew 0.4, time in 25%; Feb 2018 -1%, Mar 2020 11%, Aug 2024 3%, Apr 2025 0%
  - ratio · VIXM only in its state (1% of days): return 6.0%/yr, Sharpe 0.48, max DD -23%, worst day -15.0%, worst week -15.0%, CVaR 1 % -0.0%, skew 10.2, time in 1%; Feb 2018 3%, Mar 2020 141%, Aug 2024 -15%, Apr 2025 -1%

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.