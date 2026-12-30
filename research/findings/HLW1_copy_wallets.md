# HLW1_copy_wallets · Copy (or fade) Hyperliquid wallets ranked on their recent PnL

Run 2026-12-25T12:43:05+00:00 UTC · status **rejected** (DSR 0.02 < 0.95; bootstrap p 0.191 > 0.05; placebo p 0.209 > 0.05)

Hypothesis: Every Monday rank the wallets of a broad random sample of active Hyperliquid accounts (all-time volume
> $20 M, drawn without looking at PnL) on their perp PnL over the previous 4 or 12 weeks (dollars, return on account
value, or weekly Sharpe), using only history known that Monday. Holding the average leverage per coin of the top N
(copy) or the negative of the bottom N (fade), read k hours late and traded at the next hourly open, earns a positive
return net of taker fees, slippage and funding, after removing the crypto beta with a trailing hedge in BTC.

Why someone pays for it: If some traders have persistent skill (information, flow reading, better models), the less skilled pay
them; copying with a delay would earn part of it if their positions are slow. If losers are persistently bad
(over-leveraged retail chasing moves), fading them earns what they give away. The portfolio data show little rank
persistence in a random sample (weekly Spearman ~0), so the prior is weak.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.009515 |
| Return / vol (ann.) | 0.779396 / 0.77205 |
| Max drawdown | -0.217578 |
| Newey-West t | 0.554092 |
| DSR (108 trials) | 0.018312 |
| PBO | 0.257143 |
| Subperiod Sharpes | [1.609383, 0.437622, 0.894929] |
| Bootstrap p | 0.190809 |
| Placebo p | 0.209302 |
| Holdout | — |

Research sample ends 2026-10-31 00:00:00; best config on it: `roi_4w_n5_top_k1`. Configs tried this run: 108.

Universe: 500 random active wallets (not chosen on PnL). Positions rebuilt from each wallet's last 10,000 fills; a wallet is eligible only for weeks its fill window covers. Prices = hourly opens; returns hedged with a trailing 30-day BTC beta. Placebo = rankings taken from other weeks.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.