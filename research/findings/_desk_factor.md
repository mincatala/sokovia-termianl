# Desk · cross-sectional factors on 25 sector and country ETFs (Alphalens Reloaded)

Run 2027-01-01 · Yahoo adjusted closes · factor measured at Friday's close, forward returns from that close (1, 5, 21 sessions) · 5 quantiles · discovery 2001-2014, confirmation 2015 on.

| Factor | Horizon | IC mean disc. | IC t disc. | IC mean conf. | IC t conf. | Q5−Q1 bp/period conf. | Turnover Q5 |
|---|---|---|---|---|---|---|---|
| mom_12_1 | 1d | 0.028 | 2.28 | 0.048 | 3.70 | 10.2 | 0.14 |
| mom_12_1 | 5d | 0.026 | 1.92 | 0.007 | 0.55 | -0.3 | 0.14 |
| mom_12_1 | 21d | 0.046 | 1.88 | 0.007 | 0.29 | -10.9 | 0.14 |
| low_vol_63 | 1d | 0.028 | 1.82 | 0.003 | 0.20 | -1.7 | 0.09 |
| low_vol_63 | 5d | -0.032 | -2.10 | -0.020 | -1.48 | -9.6 | 0.09 |
| low_vol_63 | 21d | -0.030 | -1.12 | -0.015 | -0.74 | -34.7 | 0.09 |
| reversal_5 | 1d | 0.040 | 3.70 | 0.026 | 2.12 | 0.2 | 0.77 |
| reversal_5 | 5d | 0.047 | 4.32 | 0.017 | 1.55 | 6.7 | 0.77 |
| reversal_5 | 21d | 0.025 | 2.06 | 0.016 | 1.34 | 9.4 | 0.77 |
| trend_vol_adj | 1d | 0.018 | 1.54 | 0.021 | 1.73 | 5.4 | 0.18 |
| trend_vol_adj | 5d | -0.014 | -1.15 | -0.010 | -0.83 | -4.4 | 0.18 |
| trend_vol_adj | 21d | -0.012 | -0.62 | -0.008 | -0.38 | -9.2 | 0.18 |

Read: a factor is a lead only if IC has the same sign and |t| ≥ 2 in both samples, and the Q5−Q1 spread covers turnover × ~2 bp per side. Then it becomes a hypothesis in research/hypotheses and goes through the gate (H8 already rejected momentum/low-vol on these ETFs as a strategy).

Not investment advice.
