# HB30_gasoline_diesel_spread · Gasoline vs heating oil spread reverts: refiners shift the product slate

Run 2026-12-26T08:52:06+00:00 UTC · status **rejected** (DSR 0.57 < 0.95; bootstrap p 0.143 > 0.05; placebo p 0.130 > 0.05)

Hypothesis: Refiners can tilt each barrel toward gasoline or distillates within limits, and blenders and exporters move
product to the better-paid market. So the RBOB minus heating oil spread, beyond its normal seasonal swing, mean-reverts
over weeks. Trade the dollar-neutral spread against its z-score.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.380421 |
| Return / vol (ann.) | 0.022008 / 0.057852 |
| Max drawdown | -0.119586 |
| Newey-West t | 1.144965 |
| DSR (4 trials) | 0.570902 |
| PBO | 0.286 |
| Subperiod Sharpes | [0.150727, -0.258433, 0.746981] |
| Bootstrap p | 0.142857 |
| Placebo p | 0.129568 |
| Holdout | — |

Research sample ends 2023-04-06 22:00:00; best config on it: `z2.0_lb250`. Configs tried this run: 4.

EIA NYMEX contract 2, roll-stitched; long spread = long RBOB, short HO, equal dollars.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.