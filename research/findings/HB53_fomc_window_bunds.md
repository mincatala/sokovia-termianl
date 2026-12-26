# HB53_fomc_window_bunds · FOMC window spills into Bunds: euro AAA yields fall around FOMC meetings

Run 2026-12-26T09:43:32+00:00 UTC · status **rejected** (DSR 0.35 < 0.95; PBO 0.74 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.245 > 0.05)

Hypothesis: HB49 and the failure of the same window around ECB meetings (HB52) point to a Fed-specific channel: Fed
communication revises the global long-run rate path. If so, euro-area yields should also fall in the FOMC window, which
would make the trade available in Bund futures on Eurex. Hold euro AAA 5y or 10y duration only on days t-1, t, t+1 (or t,
t+1) around scheduled FOMC meetings (the 14:00 ET decision is after the European close, so day t+1 carries the reaction).

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.182538 |
| Return / vol (ann.) | 0.002296 / 0.012578 |
| Max drawdown | -0.045398 |
| Newey-West t | 0.712579 |
| DSR (4 trials) | 0.346513 |
| PBO | 0.7355 |
| Subperiod Sharpes | [-0.291274, -0.50515, 0.62044] |
| Bootstrap p | 0.244755 |
| Placebo p | 0.043189 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `10Y_A`. Configs tried this run: 4.

ECB AAA par yields; long euro duration around scheduled FOMC meetings.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.