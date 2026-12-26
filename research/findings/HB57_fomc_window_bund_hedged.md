# HB57_fomc_window_bund_hedged · FOMC window hedged with Bunds: long US duration against euro AAA duration around FOMC meetings

Run 2026-12-26T09:59:43+00:00 UTC · status **rejected** (DSR 0.30 < 0.95; bootstrap p 0.299 > 0.05)

Hypothesis: The FOMC-window premium is specific to US Treasuries (HB49 passes all checks but DSR; the same window in euro
yields, HB53, and around ECB meetings, HB52, does not work). Global rate shocks hit both curves, so a long-US / short-euro
position with matched duration should keep most of the Fed-specific premium and remove much of the common rate noise,
raising the Sharpe. Hold it only in the FOMC window.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.148062 |
| Return / vol (ann.) | 0.002992 / 0.020208 |
| Max drawdown | -0.035241 |
| Newey-West t | 0.585472 |
| DSR (4 trials) | 0.298113 |
| PBO | 0.291 |
| Subperiod Sharpes | [-0.327223, 0.380404, 0.399478] |
| Bootstrap p | 0.298701 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `US10_EA10_A`. Configs tried this run: 4.

US CMT minus euro AAA 10y, DV01-matched, in FOMC windows.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.