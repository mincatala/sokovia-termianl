# H20_crypto_funding_carry · Cross-sectional funding carry across Hyperliquid perps

Run 2026-12-24T11:43:22+00:00 UTC · status **rejected** (DSR 0.07 < 0.95; PBO 0.56 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.532 > 0.05; placebo p 0.535 > 0.05)

Hypothesis: Among the same point-in-time top 30 Hyperliquid perps, shorting the 6 with the highest trailing
average funding and buying the 6 with the lowest (window 3, 7 or 14 days), equal weight, dollar neutral, rebalanced
every 1 or 7 days, earns a positive return net of taker costs, with the funding received counted, out of sample.
H1 tested extreme funding on BTC, ETH and SOL one coin at a time and was rejected; this is the carry trade across
coins (Koijen et al. 2018 carry; crypto basis studies).

Why someone pays for it: Leveraged longs in hyped coins pay a high funding rate to keep their position; the carry trader is
paid for taking the other side and providing leverage. The risk is that the hyped coins keep rising faster than the
funding they pay, which the test measures.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.126598 |
| Return / vol (ann.) | -0.074294 / 0.586852 |
| Max drawdown | -0.805503 |
| Newey-West t | -0.15348 |
| DSR (6 trials) | 0.072402 |
| PBO | 0.5595 |
| Subperiod Sharpes | [1.59755, -0.796006, -0.905568] |
| Bootstrap p | 0.532468 |
| Placebo p | 0.534884 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `W3_reb7`. Configs tried this run: 6.

Annual price leg / funding received / costs per config (whole sample): W3_reb1 (-0.887, 0.436, 0.207); W3_reb7 (-0.452, 0.32, 0.071); W7_reb1 (-0.697, 0.416, 0.13); W7_reb7 (-0.513, 0.308, 0.064); W14_reb1 (-0.623, 0.397, 0.086); W14_reb7 (-0.684, 0.327, 0.045). The funding leg is what the carry trade is paid; the price leg is what the crowded coins did to it.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.