# H29_bond_hedge_corr · Hold the bond hedge only while stocks and bonds have been moving opposite

Run 2026-12-24T14:28:58+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; PBO 0.65 > 0.3; OOS Sharpe <= 0; bootstrap p 0.925 > 0.05; placebo p 0.282 > 0.05)

Hypothesis: From the relationship family (edge board 19, F2, valid in both samples): the SPY/IEF correlation over the
next 20 days is predicted by its trailing value (MSE gain 17 % in 2005-2018, 39 % in 2019-2026). As a rule: in a
60/40 SPY/IEF portfolio, hold the 40 % in IEF while the trailing SPY/IEF daily-return correlation is below a fixed
threshold, and in SHY (cash-like) when it is above, checked daily. Judged on the bond leg's timing: IEF minus SHY
held when the rule says so, against holding it with the same average exposure, net of costs, out of sample.

Why someone pays for it: When inflation shocks dominate, stocks and bonds fall together and the bond hedge costs money exactly when it is
needed (2022). The correlation regime is slow (it lives for years), so the recent past is a forecast. This is risk
management, not a counterparty's loss: a 60/40 holder who ignores the regime pays in drawdowns.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.316903 |
| Return / vol (ann.) | -0.006208 / 0.019589 |
| Max drawdown | -0.11163 |
| Newey-West t | -1.213058 |
| DSR (4 trials) | 0.011694 |
| PBO | 0.6535 |
| Subperiod Sharpes | [0.541354, 0.120148, -0.602163] |
| Bootstrap p | 0.925075 |
| Placebo p | 0.282392 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `win63_thr+0.0`. Configs tried this run: 4.

Context (raw, win126 thr 0): 60/40 with the rule: Sharpe 0.79, max DD -31%, 2022 -14%; static 60/40: Sharpe 0.81, max DD -31%, 2022 -16%. Share of days in IEF: 77%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.