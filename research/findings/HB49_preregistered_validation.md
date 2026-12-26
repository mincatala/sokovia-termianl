# HB49 FOMC window: pre-registered forward validation (written 26 Dec 2026, before any look at 2026 windows)

Research result: OOS Sharpe 0.54 (30y, window A = days t-1, t, t+1), subperiods 0.52 / 0.21 / 0.92, PBO 0.15,
boot p 0.010, placebo passed; rejected only on DSR 0.93 < 0.95 (trial count). The 2026 holdout was not opened.

Frozen rule: long 30-year duration (ZB/UB futures or a long-Treasury ETF) from the close two trading days before each
scheduled FOMC announcement to the close of the trading day after it (3 trading days); flat otherwise. Same for 10y as a
secondary line.

One-shot test, evaluated once on the 16 scheduled meetings of 2026 and 2027 together (2026 stays sealed until then):
- pass if the sum of 30y yield changes over the 16 windows is below 0 AND the mean daily yield change in windows is below
  the mean on all other days of 2026-2027;
- reject otherwise. No other variant, threshold or window is added. Evaluated after the December 2027 meeting.

Not investment advice.
