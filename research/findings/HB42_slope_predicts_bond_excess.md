# HB42_slope_predicts_bond_excess · The curve slope predicts 2y and 5y excess returns: own duration next month when the slope over bills is steep

Run 2026-12-26T09:13:38+00:00 UTC · status **rejected** (DSR 0.45 < 0.95; bootstrap p 0.170 > 0.05; placebo p 0.229 > 0.05)

Hypothesis: Forward rates above the bill rate are not fully realised as future rate rises: a steep curve carries a term
premium that is earned over the next months (Fama and Bliss 1987; Campbell and Shiller 1991; Cochrane and Piazzesi 2005).
Hold 2y or 5y duration (excess over 3-month bills) next month only when the slope is steep relative to its own history,
and stay out (or short) when it is flat or inverted.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.177437 |
| Return / vol (ann.) | 0.003469 / 0.019552 |
| Max drawdown | -0.105897 |
| Newey-West t | 0.985625 |
| DSR (4 trials) | 0.450683 |
| PBO | 0.0665 |
| Subperiod Sharpes | [0.326291, 0.340907, -0.132934] |
| Bootstrap p | 0.16983 |
| Placebo p | 0.229236 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `5y_lf`. Configs tried this run: 4.

Excess return over 3m bills; slope z vs 60 months; monthly.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.