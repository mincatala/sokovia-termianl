# H47_pm_weather_cheap_maker · Polymarket daily temperature buckets: passive bids on cheap buckets 12-48 h before the local day ends earn at resolution

Run 2026-12-25T12:14:03+00:00 UTC · status **rejected** (DSR 0.04 < 0.95; OOS Sharpe <= 0; bootstrap p 0.658 > 0.05)

Hypothesis: In Polymarket's daily highest/lowest temperature bucket markets (all cities, tag daily-temperature), at every
whole UTC hour from 48 h to 12 h before the end of the market's local day, take each bucket whose last traded Yes price
(a trade on No at q counts as 1 - q) is inside a band, and rest a bid for Yes at that price minus delta. The bid is
filled only if, before the next whole hour, a taker sells Yes strictly below the bid or buys No strictly above 1 - bid.
One fill per market (the first). A filled share pays 1 if the bucket resolves Yes, 0 otherwise; the maker pays no fee
(rebates ignored). TESTED ON A RANDOM SAMPLE OF EVENTS (seed 47) OUTSIDE 16-25 Dec 2026, downloaded after this file
was committed.

Why someone pays for it: Wallet study (research/findings/_wallets_study.md): the three best weather wallets (~20 % ROI on $1.9 M,
76 % maker, 84 % buys) earn 137 % on positions bought below 0.05, 59 % at 0.05-0.20 and 40 % at 0.20-0.50, entering
mostly one to two days ahead. In the 16-25 Dec taker tape, takers buying below 0.05 also earned (+21 to +40 %, $14 k).
The test asks whether the cheap side alone, without their forecast model, pays once fills require a seller through
the bid (adverse selection included).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.727231 |
| Return / vol (ann.) | -1.851926 / 2.546545 |
| Max drawdown | -0.932304 |
| Newey-West t | -0.504851 |
| DSR (4 trials) | 0.039261 |
| PBO | 0.057143 |
| Subperiod Sharpes | [-4.449839, 0.686261, 1.013214] |
| Bootstrap p | 0.658342 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-09-16 00:00:00; best config on it: `b03_15_d03`. Configs tried this run: 4.

Test data: 21893 markets, 1998 events, 3123160 taker trades, 30 Dec 2025 → 15 Dec 2026.

| Config | Fills | Events | Won | Mean bid | Net c/share | SE (event) | Feb-Jul c | Aug-Dec c |
|---|---|---|---|---|---|---|---|---|
| `b03_15_d01` | 5994 | 1670 | 0.070 | 0.079 | -0.92 | 0.27 | -0.82 | -1.02 |
| `b03_15_d03` | 4655 | 1629 | 0.068 | 0.068 | -0.02 | 0.32 | -0.15 | +0.11 |
| `b15_40_d01` | 5109 | 1675 | 0.233 | 0.259 | -2.53 | 0.28 | -1.70 | -3.37 |
| `b15_40_d03` | 4853 | 1663 | 0.226 | 0.245 | -1.91 | 0.32 | -1.13 | -2.69 |

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.