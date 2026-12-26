# HB58_fomc_window_uncertainty_sized · FOMC window sized by bond uncertainty: hold more duration into meetings when the MOVE index is high

Run 2026-12-26T09:59:45+00:00 UTC · status **rejected** (DSR 0.84 < 0.95; PBO 0.67 > 0.3)

Hypothesis: If the FOMC-window return is a premium for bearing meeting uncertainty, it should be larger when uncertainty
is higher before the meeting. Size the window-A long-duration position by the MOVE index at the entry close (close of t-2)
relative to its trailing 252-day median: larger when bond implied volatility is high, smaller when low. Average size stays
near 1, so a higher Sharpe than HB49's flat sizing means the premium scales with risk.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.566485 |
| Return / vol (ann.) | 0.024323 / 0.042936 |
| Max drawdown | -0.079703 |
| Newey-West t | 2.106677 |
| DSR (4 trials) | 0.844203 |
| PBO | 0.669 |
| Subperiod Sharpes | [-0.184517, 0.951965, 0.738586] |
| Bootstrap p | 0.025974 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `30y_bin`. Configs tried this run: 4.

FOMC window A sized by MOVE vs its 252-day median at the close of t-2.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.