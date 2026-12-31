# HB43_breakeven_oil_residual · Breakeven vs oil: when the 5y breakeven is far from the level oil implies, it reverts; trade TIPS against Treasuries

Run 2026-12-26T09:13:43+00:00 UTC · status **rejected** (DSR 0.04 < 0.95; PBO 0.72 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.795 > 0.05; placebo p 0.581 > 0.05)

Hypothesis: Short-dated breakevens are driven mostly by oil (energy is the volatile part of headline CPI). A breakeven far
below (above) its oil-implied level reflects a TIPS liquidity shock (forced selling of TIPS in stress, fund flows) rather
than news about inflation, and reverts within weeks as liquidity returns (Fleckenstein, Longstaff and Lustig 2014 on TIPS
mispricing). Regress T5YIE on log WTI over the past year, take the residual z, and hold TIP hedged with IEF against it.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.203629 |
| Return / vol (ann.) | -0.003818 / 0.018749 |
| Max drawdown | -0.084937 |
| Newey-West t | -0.692622 |
| DSR (4 trials) | 0.037168 |
| PBO | 0.725 |
| Subperiod Sharpes | [-0.379226, -0.327779, 0.040489] |
| Bootstrap p | 0.795205 |
| Placebo p | 0.581395 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `z2.0_w126`. Configs tried this run: 4.

T5YIE residual on log WTI (rolling OLS), z vs 252 days; TIP minus IEF beta.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.