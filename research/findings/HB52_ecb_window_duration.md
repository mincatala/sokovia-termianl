# HB52_ecb_window_duration · ECB window: euro-area AAA yields fall around ECB monetary policy meetings; hold euro duration only in those windows

Run 2026-12-26T09:42:51+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.92 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.962 > 0.05; placebo p 0.664 > 0.05)

Hypothesis: The FOMC window effect (HB49) comes from a risk premium for bearing central-bank uncertainty, paid when the
meeting resolves it, and from repeated downward revisions of the expected policy path. If that is the mechanism, it should
also hold for the ECB. Holding euro-area AAA 5y or 10y duration (Bund futures) only around ECB monetary policy meetings
earns more than holding it on random days. An out-of-market replication of HB49, tradable on Eurex from Spain.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.521326 |
| Return / vol (ann.) | -0.005191 / 0.009958 |
| Max drawdown | -0.074851 |
| Newey-West t | -1.788148 |
| DSR (4 trials) | 0.001335 |
| PBO | 0.923 |
| Subperiod Sharpes | [-0.317636, -0.22766, -0.830647] |
| Bootstrap p | 0.962038 |
| Placebo p | 0.664452 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `5Y_A`. Configs tried this run: 4.

ECB AAA par yields; long euro duration around ECB monetary policy meetings.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.