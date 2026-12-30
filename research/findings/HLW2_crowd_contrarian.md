# HLW2_crowd_contrarian · Fade the crowd: Hyperliquid perps that a random sample of active wallets is most net long

Run 2026-12-25T12:46:26+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.583 > 0.05; placebo p 0.794 > 0.05)

Hypothesis: Across the Hyperliquid perps with candles, the coins where a random sample of active wallets is most net
long (net / gross notional of the sample, positions rebuilt from fills, read k hours late) underperform the coins
where it is most net short over the next day. Short the top tercile/quintile, long the bottom, dollar neutral, rebalanced
every 24 h at the hourly open, beats zero net of fees, slippage and funding.

Why someone pays for it: Most retail perp traders lose (the fill-window PnL of the random sample is negative on aggregate); if their
net positioning is a crowding indicator, the side they pile into gets squeezed or pays the market makers. Who pays:
the crowd itself, through funding and adverse moves. Against it: H20 found that funding-crowded coins keep trending
(anti-carry), so crowding may be momentum, not reversal.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.444509 |
| Return / vol (ann.) | -0.042145 / 0.094812 |
| Max drawdown | -0.053755 |
| Newey-West t | -0.213144 |
| DSR (8 trials) | 0.046548 |
| PBO | 0.242857 |
| Subperiod Sharpes | [-4.9369, 7.074957, -2.216335] |
| Bootstrap p | 0.583417 |
| Placebo p | 0.79402 |
| Holdout | — |

Research sample ends 2026-10-26 00:00:00; best config on it: `tercile_k1_follow`. Configs tried this run: 8.

Crowd = 500 random active wallets; a wallet's positions count only inside its fill window. Dollar neutral, rebalanced every 24 h at hourly opens; costs and funding included.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.