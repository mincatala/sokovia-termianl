# H31_factor_residual_weekly · H30's residual reversal rebalanced weekly, to pay less for it

Run 2026-12-24T14:47:30+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.894 > 0.05; placebo p 0.156 > 0.05)

Hypothesis: Child of H30, written after seeing it: H30's residual reversal earned about +5 % a year gross (placebo p 0.003)
but paid 11-17 % in costs by trading daily. Same residual (six tradable factors, rolling 252-day betas known the day
before, 10-day residual z), positions set only every 5th day and held 5 days, entry |z| >= 1.5 or 2.0. Net of the
same costs it is positive out of sample. Born from a seen result: its trials add to H30's in spirit, and the DSR
counts both.

Why someone pays for it: Same payer as H30. Weekly rebalancing cuts turnover about 5x; the question is whether the reversal survives a 5-day hold.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.345874 |
| Return / vol (ann.) | -0.032475 / 0.093892 |
| Max drawdown | -0.390434 |
| Newey-West t | -1.20061 |
| DSR (2 trials) | 0.048942 |
| PBO | 0.1475 |
| Subperiod Sharpes | [-0.386318, -0.171812, -0.551469] |
| Bootstrap p | 0.894106 |
| Placebo p | 0.156146 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `L10_z1.5`. Configs tried this run: 2.

Gross vs cost per year by config: L10_z1.5: gross 2.0%, cost 4.6%; L10_z2.0: gross -3.7%, cost 3.3%. Universe 39 ETFs, factors SPY, IEF, UUP, GLD, DBC, HYG, betas 252 days, residual vol 60 days.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.