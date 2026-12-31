# HB59_index_extension_size · Month-end index extension size: Treasury month-end gains are larger in months with more new duration to add to the index

Run 2026-12-26T10:28:42+00:00 UTC · status **rejected** (DSR 0.70 < 0.95; PBO 0.59 > 0.3)

Hypothesis: The month-end Treasury rally (HB12, ZF trade) comes from index funds and benchmarked managers buying duration when
the Bloomberg Treasury indices add the month's new issues at month-end. The amount they must buy scales with the extension,
which scales with the duration of the coupon securities settling in the month (refunding months with new 10y/30y issues add
the most). So the month-end return should be larger when the month's new duration is large relative to the past year, and
smaller when it is small. Trade it as an overlay on the month-end window: +0.5 units of duration in high-extension months,
-0.5 in low ones, nothing otherwise.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.338077 |
| Return / vol (ann.) | 0.004442 / 0.013138 |
| Max drawdown | -0.053612 |
| Newey-West t | 1.63737 |
| DSR (4 trials) | 0.704862 |
| PBO | 0.5865 |
| Subperiod Sharpes | [0.076971, 0.4902, 0.553102] |
| Bootstrap p | 0.040959 |
| Placebo p | 0.043189 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `10y_med`. Configs tried this run: 4.

Overlay on the month-end window sized by the index-extension proxy (Fiscal Data auctions).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.