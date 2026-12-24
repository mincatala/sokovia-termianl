# H17_polymarket_price_moves · Polymarket macro prices trend or revert before the release: trade the move, not the outcome

Run 2026-12-24T11:27:36+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.978 > 0.05)

Hypothesis: Instead of holding a bucket to resolution, trade its price: after a move of more than a threshold over the last
k 12-hour buckets, take a position for the next 12 hours, in the direction of the move (momentum) or against it
(reversal), and close it. Only trades that close at least 24 hours before the market's end date count, so no trade
holds through the release: the profit comes from price moves, not from knowing the outcome.

Why someone pays for it: Momentum: news (ADP, claims, Fed speakers, gasoline) reaches a thin crowd slowly and prices under-react.
Reversal: thin books overshoot on one large order and come back. Who pays: impatient or late bettors. Trap: last-trade
prices bounce between bid and ask, which looks like reversal; the 2-cent round-trip cost and the 0.05-0.95 band are
there for that, and a 4-cent run is reported as a robustness check.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -2.000984 |
| Return / vol (ann.) | -1.448529 / 0.723908 |
| Max drawdown | -0.985953 |
| Newey-West t | -2.109591 |
| DSR (8 trials) | 0.0 |
| PBO | 0.0 |
| Subperiod Sharpes | [-3.004531, -4.487986, 1.103708] |
| Bootstrap p | 0.978022 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-25 00:00:00; best config on it: `reversal_k1_thr0.06`. Configs tried this run: 8.

1726 markets, 150933 tradable 12-hour steps, 13 Dec 2023 → 22 Dec 2026. $200 compounding, 20 % gross per 12 hours, whole sample (holdout included):

| Config | Trades | Hit | Final $ (2 c) | Final $ (4 c) |
|---|---|---|---|---|
| `momentum_k1_thr0.03` | 18966 | 21% | 0 | 0 |
| `momentum_k1_thr0.06` | 9258 | 24% | 0 | 0 |
| `momentum_k2_thr0.03` | 25345 | 19% | 0 | 0 |
| `momentum_k2_thr0.06` | 13080 | 21% | 0 | 0 |
| `reversal_k1_thr0.03` | 18966 | 35% | 0 | 0 |
| `reversal_k1_thr0.06` | 9258 | 39% | 8 | 0 |
| `reversal_k2_thr0.03` | 25345 | 31% | 0 | 0 |
| `reversal_k2_thr0.06` | 13080 | 36% | 0 | 0 |

Gross of costs (descriptive, no new trial): after a 3-cent (6-cent) move the next 12 hours give back 1.2 (1.9) cents per share on average. That is the bid-ask bounce of last-trade prices: smaller than the 2-cent round trip a taker pays. Only a maker who earns the spread could collect it, and that needs order-book and fill data this test does not have.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.