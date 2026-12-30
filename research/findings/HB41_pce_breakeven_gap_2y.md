# HB41_pce_breakeven_gap_2y · Core PCE vs 5y breakeven gap: when realised core inflation runs above what the market prices, 2-year yields rise next month

Run 2026-12-26T09:10:47+00:00 UTC · status **rejected** (DSR 0.91 < 0.95; PBO 0.53 > 0.3; fewer than 2 of 3 subperiods positive; placebo p 0.056 > 0.05)

Hypothesis: The Fed targets core PCE and the 2-year yield is the market's expected Fed path. The 5-year breakeven is the
market's inflation expectation. When realised core PCE inflation (year on year) runs well above the breakeven, the market is
pricing inflation, and therefore policy, too low: the Fed's reaction (and data surprises that follow from inflation
persistence) push 2-year yields up over the next month. When core PCE runs below the breakeven, 2-year yields fall.
Requested by the owner on 26 Dec 2026; registered before looking at the relation.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.648746 |
| Return / vol (ann.) | 0.009369 / 0.014442 |
| Max drawdown | -0.021586 |
| Newey-West t | 2.529657 |
| DSR (4 trials) | 0.906411 |
| PBO | 0.53 |
| Subperiod Sharpes | [-0.012957, -0.121288, 1.361204] |
| Bootstrap p | 0.016983 |
| Placebo p | 0.056478 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `chg3_sign`. Configs tried this run: 4.

core PCE yoy (known with a 2-month lag) minus 5y breakeven; 2y duration next month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.