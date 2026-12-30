# HB23_vix_settlement_bias · VIX settlement bias: long the expiring VIX future into its Wednesday-morning settlement

Run 2026-12-26T08:39:29+00:00 UTC · status **rejected** (DSR 0.29 < 0.95; PBO 0.83 > 0.3; OOS Sharpe <= 0; bootstrap p 0.523 > 0.05; placebo p 0.555 > 0.05)

Hypothesis: Monthly VIX futures settle to the Special Opening Quotation (VRO), computed from an opening auction of
out-of-the-money S&P 500 options. Hedgers of VIX positions must trade those options in that auction, pushing the settlement
value up (Griffin and Shams 2018). Buying the expiring VIX future at the settle of the day before expiry (or two days before)
and holding to the final settlement earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.011185 |
| Return / vol (ann.) | -0.001697 / 0.151685 |
| Max drawdown | -0.394547 |
| Newey-West t | -0.030246 |
| DSR (2 trials) | 0.291247 |
| PBO | 0.8325 |
| Subperiod Sharpes | [-0.868276, 0.264637, 0.697273] |
| Bootstrap p | 0.523477 |
| Placebo p | 0.554817 |
| Holdout | — |

Research sample ends 2025-12-16 14:00:00; best config on it: `entry_1d`. Configs tried this run: 2.

Cboe CFE per-contract settles; the last day's return runs to the final settlement (VRO).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.