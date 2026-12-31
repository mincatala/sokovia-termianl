# HB56_cpi_momentum_breakeven_carry · Inflation carry: own TIPS over Treasuries when recent core CPI runs above the 5y breakeven

Run 2026-12-26T09:54:03+00:00 UTC · status **rejected** (DSR 0.13 < 0.95; PBO 0.33 > 0.3; OOS Sharpe <= 0; bootstrap p 0.506 > 0.05; placebo p 0.485 > 0.05)

Hypothesis: TIPS principal accrues realised CPI; nominal Treasuries do not. A TIPS-minus-Treasury position therefore earns
roughly realised inflation minus the breakeven over the holding period, plus the change in the breakeven. Inflation is
persistent month to month and breakevens are anchored to the long-run target, so when recent core inflation (annualised
3-month or 6-month, from the latest first print) runs above the 5y breakeven, the long-breakeven position earns positive
carry and its breakeven tends not to fall; when it runs below, the short side earns.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.016306 |
| Return / vol (ann.) | -0.000495 / 0.030372 |
| Max drawdown | -0.110087 |
| Newey-West t | -0.054558 |
| DSR (4 trials) | 0.133481 |
| PBO | 0.3295 |
| Subperiod Sharpes | [0.089326, -0.233284, 0.144146] |
| Bootstrap p | 0.506494 |
| Placebo p | 0.48505 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `m6_all`. Configs tried this run: 4.

TIP minus IEF beta; sign of core CPI momentum (first prints) minus 5y breakeven.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.