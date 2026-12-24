# H26_copper_gold_rates · Copper/gold momentum → 10-year Treasury direction (Simon White, Bloomberg, via ZeroHedge)

Run 2026-12-24T14:06:55+00:00 UTC · status **rejected** (DSR 0.31 < 0.95; PBO 0.42 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.459 > 0.05; placebo p 0.206 > 0.05)

Hypothesis: When the copper/gold price ratio (HG=F / GC=F) rose over the past L days, a short IEF position for the next
21 days (long when it fell) earns more than the same position taken from IEF's own L-day trend, net of costs, out of sample.

Why someone pays for it: Copper prices global growth, gold prices fear and real-rate hedging; the ratio leads nominal yields in the
author's charts. Prior 6 %: the author concedes the 2023 break, and the ratio mostly tracks growth momentum that yields
already price; IEF trend (part of H7) is the benchmark it must beat.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.007473 |
| Return / vol (ann.) | 0.000523 / 0.070054 |
| Max drawdown | -0.241966 |
| Newey-West t | 0.02963 |
| DSR (2 trials) | 0.311392 |
| PBO | 0.418 |
| Subperiod Sharpes | [-0.021613, -0.056757, 0.047761] |
| Bootstrap p | 0.458541 |
| Placebo p | 0.20598 |
| Holdout | — |

Research sample ends 2025-12-23 00:00:00; best config on it: `L126`. Configs tried this run: 2.

Scored as the difference with the IEF own-trend position. Raw daily Sharpe of the copper/gold position alone (full sample, not annualised): {'L63': 0.01, 'L126': 0.01}; annualised about 0.38 and 0.22 (check run 24 Dec), i.e. it is the bond's own trend.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.