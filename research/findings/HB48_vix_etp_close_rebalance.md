# HB48_vix_etp_close_rebalance · VIX ETP close rebalancing: after a VIX futures rise, leveraged and inverse ETPs must buy at the close; the overshoot reverts the next day

Run 2026-12-26T09:24:53+00:00 UTC · status **rejected** (DSR 0.06 < 0.95; PBO 0.42 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.710 > 0.05; placebo p 0.096 > 0.05)

Hypothesis: Leveraged long VIX ETPs (UVXY, UVIX) and inverse ones (SVXY, SVIX) rebalance daily at the close in the same
direction as the day's move of the short-term VIX futures index: after a rise both must buy VIX futures in the last hour,
after a fall both must sell (BIS 2018). The forced flow pushes the settlement away from fair value, and the excess reverts
the next day. Hold the futures index against the sign of today's move over the next day.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.194404 |
| Return / vol (ann.) | -0.133097 / 0.68464 |
| Max drawdown | -0.986882 |
| Newey-West t | -0.552282 |
| DSR (4 trials) | 0.05533 |
| PBO | 0.419 |
| Subperiod Sharpes | [-0.328201, -0.070892, -0.201006] |
| Bootstrap p | 0.71029 |
| Placebo p | 0.096346 |
| Holdout | — |

Research sample ends 2025-12-17 18:00:00; best config on it: `cm_all`. Configs tried this run: 4.

Cboe VX settlements; fade the day's move of the 1M blend over the next day.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.