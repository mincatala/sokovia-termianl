# HB50_post_fomc_giveback_short · Post-FOMC give-back: short Treasuries on the third trading day after a scheduled FOMC meeting

Run 2026-12-26T09:39:08+00:00 UTC · status **rejected** (DSR 0.78 < 0.95)

Hypothesis: Yields fall in the window around FOMC meetings (HB49) partly because a risk premium for bearing the meeting's
uncertainty is paid out; part of the move is temporary. The communication blackout ends at midnight the day after the
meeting, officials speak from the next day, and the market re-prices the dovish read over the following days. So yields
rise on the third trading day after the meeting. Found in a scan of the FOMC cycle (26 Dec 2026): day 3 10y +0.56 bp
(t 1.2) in 1990-2007 and +1.27 bp (t 2.5) in 2008-2025, 2y +0.65 and +1.35 bp; the other days of the cycle do not agree
across halves. Owner wants short-only bond trades.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.385835 |
| Return / vol (ann.) | 0.006239 / 0.016169 |
| Max drawdown | -0.051422 |
| Newey-West t | 1.787085 |
| DSR (4 trials) | 0.777618 |
| PBO | 0.092 |
| Subperiod Sharpes | [0.380234, 0.108772, 0.590963] |
| Bootstrap p | 0.037962 |
| Placebo p | 0.013289 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `10y_d34`. Configs tried this run: 4.

FRED CMT; short duration on day 3 (or 3-4) after scheduled FOMC meetings.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.