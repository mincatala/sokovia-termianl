# SW2_scanner_xgb_rank · Stock scanner: XGBoost ranking of the day's long signals, walk-forward with purge

Run 2026-12-26T16:59:33+00:00 UTC · status **rejected** (DSR 0.51 < 0.95; PBO 0.31 > 0.3; bootstrap p 0.281 > 0.05)

Hypothesis: A gradient-boosted regression (XGBoost) trained only on past signals, with features known at the signal
close, ranks the day's long scanner signals (breakout, gap, tight base; same rules as SW1) so that the 5 best-ranked
earn more over the next 10 sessions than all of the day's long signals. Days with fewer than 5 signals hold all of
them. Book as in SW1 (daily cohorts, equal weight, 10 sessions). PnL = top-5 book - all-long-signal book.
Features (fixed, 25): setup (3 flags); RS percentile and its 21-session change; relative volume; gap; 10-day range /
ADR; ADR %; ATR % of price; distance to the 52-week high; close vs 50-day and 200-day; RSI(2); log dollar volume;
1-, 3- and 6-month returns; SPY vs its 200-day; SPY 10-day vs 20-day; % of stocks above the 50-day and 200-day;
VIX close; the setup's count today vs its 140-session median; sector score parts (cycle phase, Fed stance, momentum).
Target: 10-session forward excess over the universe mean, winsorised at 1 %/99 % inside each training set.
Training: expanding window by calendar year, first test year 2009, refit every year; training labels that end on
or after the test year's first session are dropped (purge) plus a 5-session embargo. Fixed rounds, no early stopping.

Why someone pays for it: Pau's request (26 Dec): add XGBoost on top of the scanner without overfitting. Overfitting controls fixed
here before any run: a 2-config grid, shallow trees with strong regularisation, yearly walk-forward with purge and
embargo, every trial counted in the DSR, a within-day label-shuffle placebo, and the 365-day holdout opened once.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.168878 |
| Return / vol (ann.) | 0.01098 / 0.065015 |
| Max drawdown | -0.170513 |
| Newey-West t | 0.553933 |
| DSR (2 trials) | 0.50748 |
| PBO | 0.307 |
| Subperiod Sharpes | [0.467564, -0.168364, 0.245584] |
| Bootstrap p | 0.280719 |
| Placebo p | 0.047619 |
| Holdout | — |

Research sample ends 2025-12-24 21:00:00; best config on it: `xgb_d3_top5`. Configs tried this run: 2.

Signals 2009+: 102,224 on 4,402 days (median 22 a day). Mean daily rank IC of the prediction vs the 10-session excess: {"2": 0.0051, "3": 0.0046}. Benchmarks (annualised Sharpe of the book difference, not gated): top 5 by RS minus all = 0.31; all long signals minus nothing (raw book) = -0.20. Within-day label-shuffle placebo for `xgb_d3_top5`: p = 0.048 over 20 refits (null Sharpes per day [-0.0388, -0.0292, -0.0295, -0.0188, -0.0266, -0.0165, -0.0257, -0.0148, -0.0145, -0.0311, -0.0251, -0.0035, -0.0096, -0.0057, -0.0104, -0.0383, -0.0115, -0.0284, -0.0423, -0.0223]). Survivorship as in SW1.

Caveat found after the run: the label-shuffle placebo compared Sharpes over 2009-2026 including the holdout year (the gate's own numbers stop before it), so its p (0.048) is not clean; it does not change the verdict, which the DSR, PBO and bootstrap already decide. The model's daily rank IC is 0.005: XGBoost found almost nothing to rank on, and a plain RS ranking did better (0.31, not gated).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.