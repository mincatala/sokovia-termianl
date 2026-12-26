# HB32_leveraged_etf_rebalance · Leveraged ETF rebalancing: forced buying into the close after a big up day (selling after a down day) reverses the next day

Run 2026-12-26T08:57:41+00:00 UTC · status **rejected** (DSR 0.50 < 0.95; PBO 0.89 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.143 > 0.05)

Hypothesis: Leveraged and inverse ETFs must rebalance every day in the direction of the day's move, near the close
(Cheng and Madhavan 2009). That forced flow pushes the close past fair value after a large move, and the excess unwinds the
next day. So after a day with |return| above a threshold, holding the index against that day's sign over the next
day earns a positive return.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.269728 |
| Return / vol (ann.) | 0.018636 / 0.069091 |
| Max drawdown | -0.166227 |
| Newey-West t | 0.940074 |
| DSR (4 trials) | 0.501424 |
| PBO | 0.889 |
| Subperiod Sharpes | [-0.162539, 0.73219, -0.249113] |
| Bootstrap p | 0.142857 |
| Placebo p | 0.009967 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `k2_cc`. Configs tried this run: 4.

SPY/QQQ/IWM equal weight; fade days with |r| > k x 60-day sd; next day close-to-close (1 bp per change) or open-to-close (round trip 2 bp).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.