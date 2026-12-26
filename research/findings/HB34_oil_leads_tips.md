# HB34_oil_leads_tips · Oil leads TIPS breakevens by a day: today's energy move predicts tomorrow's TIPS return over duration-matched Treasuries

Run 2026-12-26T09:01:07+00:00 UTC · status **rejected** (DSR 0.67 < 0.95)

Hypothesis: Inflation breakevens should move with oil the same day, but the TIPS market is thin (dealer inventories, a large
part held by the Fed and buy-and-hold funds), so TIPS prices absorb an oil move partly the next day. Found by the data-first
lead-lag scan of 26 Dec 2026: XLE(t) vs TIP-minus-beta-IEF(t+1) corr +0.23, +0.09, +0.12, +0.14, +0.10 in 2004-09, 2010-14,
2015-19, 2020-22 and 2023-25 (2026 not looked at). Hold TIP hedged with IEF tomorrow in the sign of today's energy move.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.466095 |
| Return / vol (ann.) | 0.011685 / 0.02507 |
| Max drawdown | -0.049659 |
| Newey-West t | 1.94418 |
| DSR (4 trials) | 0.668625 |
| PBO | 0.0005 |
| Subperiod Sharpes | [0.311612, 0.443189, 0.662231] |
| Bootstrap p | 0.03996 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `XLE_1sd`. Configs tried this run: 4.

TIP minus rolling IEF beta, next day, in the sign of today's XLE/USO return.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.