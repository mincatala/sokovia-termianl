# H6_cot_contrarian · Extreme speculative positioning (CFTC) as a contrarian signal

Run 2026-12-23T20:15:18+00:00 UTC · status **rejected** (DSR 0.29 < 0.95; fewer than 2 of 3 subperiods positive; bootstrap p 0.137 > 0.05; placebo p 0.090 > 0.05)

Hypothesis: When large speculators' net position as a share of open interest (CFTC legacy, non-commercial) is extreme
against its own past 1-3 years (|z| above 1.5-2), the market moves against them over the following weeks. Fading
the extreme across 10 futures markets (6 currencies, 10-year note, WTI, gold, S&P 500) earns money net of costs
out of sample.

Why someone pays for it: Crowded trades unwind: when everyone who wants the position already has it, the marginal flow can only
be the exit. Commercial hedgers are on the other side and get paid for liquidity.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.181062 |
| Return / vol (ann.) | 0.002114 / 0.011673 |
| Max drawdown | -0.047726 |
| Newey-West t | 0.905146 |
| DSR (8 trials) | 0.285131 |
| PBO | 0.091 |
| Subperiod Sharpes | [-0.103937, 0.689586, -0.088133] |
| Bootstrap p | 0.136863 |
| Placebo p | 0.089701 |
| Holdout | — |

Research sample ends 2025-12-23 22:00:00; best config on it: `L52_z2.0_holdwhile`. Configs tried this run: 8.

Markets: EUR, JPY, GBP, CHF, CAD, AUD, UST10, WTI, GOLD, ES. FX is spot (no carry); WTI history ends 2024-04 (EIA).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.