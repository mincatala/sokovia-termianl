# H12_polymarket_mom_yoy · Polymarket's CPI m/m and y/y markets disagree about the same number

Run 2026-12-24T11:11:21+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.53 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.999 > 0.05)

Hypothesis: The CPI (and core CPI) y/y print is fixed by the m/m print and two index levels already published (last month
and twelve months ago). The m/m market's buckets therefore imply a price for every y/y bucket. When the y/y price
differs from the m/m-implied one by more than the edge, buy the cheap side of the y/y market (config `yoy`) or of the
m/m market (config `mom`, implied the other way). No Sokovia forecast is needed: it is relative value between two
markets on one number.

Why someone pays for it: The two markets have separate, thin order books and different crowds; a bettor who trades one rarely checks
the other. Who pays: whichever crowd is less informed that month.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -2.141735 |
| Return / vol (ann.) | -0.194434 / 0.090783 |
| Max drawdown | -0.237064 |
| Newey-West t | -3.179756 |
| DSR (4 trials) | 0.0 |
| PBO | 0.528571 |
| Subperiod Sharpes | [-1.4413, -2.597168, -2.924138] |
| Bootstrap p | 0.999001 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-13 00:00:00; best config on it: `edge0.10_yoy`. Configs tried this run: 4.

$200 simulated over the whole sample (research + holdout):

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `edge0.05_yoy` | 52 | 37% | 121 | -40% |
| `edge0.05_mom` | 59 | 44% | 137 | -32% |
| `edge0.10_yoy` | 31 | 35% | 150 | -25% |
| `edge0.10_mom` | 40 | 42% | 159 | -23% |

The table covers the holdout too, so the holdout is spent once read. No placebo for these rules (they have no signal series to shift); the other checks apply. Prices are the last traded 12-hour price, not an executable quote.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.