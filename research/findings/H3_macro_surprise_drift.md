# H3_macro_surprise_drift · Treasuries and the dollar keep drifting after a US macro surprise

Run 2026-12-23T20:58:02+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; bootstrap p 0.807 > 0.05; placebo p 0.206 > 0.05)

Hypothesis: After a payrolls, core CPI or unemployment release, the 2-year and 10-year Treasury and the broad dollar
keep moving in the direction of the surprise for 1-5 days after the release-day close. Positioned at that close
(short bonds and long dollar after a hot surprise, the reverse after a soft one), the trade earns money net of
costs, out of sample.

Why someone pays for it: Slow-moving investors (real money, reserve managers, risk-parity rebalancing) adjust over days, and
dealers who absorb the first flow lay it off gradually; the drift pays those who trade first. Documented for FX and
rates by the post-announcement-drift literature, but it may have been arbitraged away.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.198105 |
| Return / vol (ann.) | -0.007639 / 0.038561 |
| Max drawdown | -0.203503 |
| Newey-West t | -0.799809 |
| DSR (18 trials) | 0.000113 |
| PBO | 0.0895 |
| Subperiod Sharpes | [-1.121357, 0.153036, 0.049134] |
| Bootstrap p | 0.807193 |
| Placebo p | 0.20598 |
| Holdout | — |

Research sample ends 2025-12-21 22:00:00; best config on it: `ust10_hold5_thr0.0`. Configs tried this run: 18.

620 release days since 2001-02. Sanity check, release-day 2y yield change vs score: rank corr 0.21 (n 618): the proxy does capture surprises.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.