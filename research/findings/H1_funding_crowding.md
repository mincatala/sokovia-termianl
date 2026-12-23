# H1_funding_crowding · Extreme perp funding precedes reversal (crowded positioning)

Run 2026-12-23T16:42:22+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; PBO 0.63 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.735 > 0.05; placebo p 0.276 > 0.05)

Hypothesis: When the 24 h average funding rate of BTC, ETH or SOL perps is extreme against its own recent history (30 or 90 days),
the crowded side loses over the next 1-3 days: a contrarian position earns a positive return net of fees,
slippage and the funding it pays or earns.

Why someone pays for it: Leveraged traders pay funding to hold a crowded position; when it unwinds (liquidations, de-risking)
price moves against them. The counterparty is paid for providing liquidity to the crowd.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.452528 |
| Return / vol (ann.) | -0.14259 / 0.315097 |
| Max drawdown | -0.504314 |
| Newey-West t | -0.615325 |
| DSR (24 trials) | 0.005734 |
| PBO | 0.6275 |
| Subperiod Sharpes | [-0.628734, 0.007498, -0.934548] |
| Bootstrap p | 0.735265 |
| Placebo p | 0.275748 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `BTC_win270_z1.5_hold3`. Configs tried this run: 24.

Venue hyperliquid. Rank IC of minus the BTC funding z (270 bars) with forward returns (bars of 8 h: ic, t, n): 1: 0.003, 0.19, 3831; 3: 0.026, 0.93, 1277; 9: 0.024, 0.48, 425

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.