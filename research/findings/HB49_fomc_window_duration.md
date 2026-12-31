# HB49_fomc_window_duration · FOMC window: long-term Treasury yields fall in the days around scheduled FOMC meetings; hold duration only in those windows

Run 2026-12-26T09:30:27+00:00 UTC · status **rejected** (DSR 0.93 < 0.95)

Hypothesis: Hillenbrand (The Fed and the Secular Decline in Interest Rates) finds that the secular fall in long-term US
yields since 1980 happened almost entirely in narrow windows around FOMC meetings: Fed communication repeatedly led
markets to revise down their long-run rate path. If markets still systematically over-price the long-run path before a
meeting, holding 10y or 30y duration only in a short window around each scheduled meeting earns a positive excess return
over holding it on random days.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.544307 |
| Return / vol (ann.) | 0.024844 / 0.045643 |
| Max drawdown | -0.172788 |
| Newey-West t | 2.424342 |
| DSR (4 trials) | 0.932557 |
| PBO | 0.1505 |
| Subperiod Sharpes | [0.516361, 0.20834, 0.915054] |
| Bootstrap p | 0.00999 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `30y_A`. Configs tried this run: 4.

FRED CMT, r = -D dy; long duration on days around scheduled FOMC meetings.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.