# Relationship family 19 (edge board 19, fixed before the test)

Run once, 24 Dec 2026. Rule in `docs/edge-board/19-family.md`. Skill = naive loss − model loss (> 0 good); p one-sided DM (Newey-West). BH q = 0.10 over the 7 confirmation p.

| Id | Test | Disc skill (rel.) | Disc p | Conf skill (rel.) | Conf p | BH adj p | Valid |
|---|---|---|---|---|---|---|---|
| F1 | QLIKE HAR → HAR + VIX | 0.08555 (+20%) | 3.1e-09 | 0.08246 (+19%) | 1.1e-05 | 0.000 | **yes** |
| F2 | MSE corr(SPY, IEF) next 20d | 0.0239 (+17%) | 0.0051 | 0.08669 (+39%) | 0.00065 | 0.002 | **yes** |
| F3 | QLIKE (ΔDGS2)² with release-day multiplier | 0.02389 (+2%) | 0.00097 | 0.04837 (+4%) | 0.00079 | 0.002 | **yes** |
| F4 | MSE Fisher-z sector correlation | 0.001111 (+2%) | 0.16 | -0.0006966 (-1%) | 0.65 | 0.755 | no |
| F5 | MSE last-3-session SPY−IEF vs zero | 2.656e-05 (+7%) | 0.042 | -1.585e-05 (-5%) | 0.79 | 0.795 | no |
| F6 | MSE next-126d corr(S&P, bond return) with CPI y/y | -3.848e-05 (-0%) | 0.51 | 0.001116 (+2%) | 0.36 | 0.499 | no |
| F7 | roll-window spread change minus other weeks | 0.006513 | 1.1e-09 | 0.001032 | 0.31 | 0.499 | no |

F3 release-day variance ratio of (ΔDGS2)²: 1.74x in 1999-2018, 2.74x in 2019-2026.
F6 coefficient on CPI y/y (full sample) +1.42: higher inflation, stocks and bond returns more positively correlated (they fall together), as theory says; but it adds nothing out of sample to the trailing correlation. (The family table wrote this sign as − by mistake; the test is on MSE skill, so the sign slip changes nothing.)
F7: the index-roll effect on energy calendar spreads was strong to 2018 (p 1e-9) and faded in 2019-2024: a structural break, as the video warns.

Valid relationships: F1 (positive control, the pipeline works), **F2 stock-bond correlation persists**, **F3 CPI/payroll days carry about 2-3x the 2y variance**. Strategy from F2: H29 (rejected: predicting the correlation does not predict the bond leg's return).

Not investment advice.