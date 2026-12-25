# H42_pm_fade_first_outcome · Polymarket: buy the second outcome when the first trades 0.15-0.70 one day before closing, net of half-spread and taker fee (third untouched sample)

Run 2026-12-25T08:31:48+00:00 UTC · status **rejected** (DSR 0.78 < 0.95; bootstrap p 0.070 > 0.05)

Hypothesis: Stage 2 of the H41 lead. In ordinary binary markets (not auto-generated crypto price markets), at
closing time minus 1 day take the last 12-hour price p of the first outcome with tk <= that time. If the price
moved in the previous 72 hours (not stale) and p is in the config's range, buy the SECOND outcome at
1 - p + half-spread + taker fee and hold to resolution. Tested ONLY on a third uniform random sample of pm_universe
that excludes every market in pm_universe_sample and pm_fresh_sample (pm_third_sample / pm_third_prices, downloaded
after this file was written). Checked on 25 Dec 2026 against live books: the data-api price is the order-book
midpoint (7 of 10 markets with a spread >= 2 c matched it exactly; none matched the last trade), so entry costs half
the spread plus the fee, not a full round trip.

Why someone pays for it: H41 (fresh sample): first outcome at 0.15-0.70 the day before closing wins 4.3 c less than its price,
p = 3e-8, same in both halves. Seen while designing (stage 1 + fresh samples, already used): Yes/No questions
-7.4 c in both halves, sports -3.7 c in both halves, weather/tweet ranges +1.3 c. That design look is why the
test runs on a sample nobody has seen.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 1.074057 |
| Return / vol (ann.) | 0.286475 / 0.266723 |
| Max drawdown | -0.212209 |
| Newey-West t | 1.465326 |
| DSR (3 trials) | 0.780842 |
| PBO | 0.2585 |
| Subperiod Sharpes | [-0.807997, 2.558654, 0.69133] |
| Bootstrap p | 0.06993 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-07 00:00:00; best config on it: `yes_15_70`. Configs tried this run: 3.

Third sample: 20000 markets, 22957 snapshots; bets on 640 days, 17 Feb 2023 → 04 Dec 2026. Price = data-api 12-hour midpoint.

| Config | Bets | Events | Mean p | Second won | Net c/share (1.5 c) | p one-sided | Net c (3 c stress) | Disc / conf net c |
|---|---|---|---|---|---|---|---|---|
| `all_30_70` | 4438 | 3603 | 0.478 | 0.559 | +0.99 | 0.115 | -0.51 | -0.2 / +1.3 |
| `yes_15_70` | 3606 | 2801 | 0.366 | 0.675 | +1.61 | 0.0265 | +0.11 | +1.7 / +1.6 |
| `sport_30_70` | 2695 | 2237 | 0.486 | 0.553 | +1.10 | 0.136 | -0.40 | -2.5 / +1.8 |

Placebo-style mirror (buy the FIRST outcome at p + 1.5 c + fee, same snapshots): `all_30_70` -6.40 c, `yes_15_70` -6.73 c, `sport_30_70` -6.53 c

Fee 0.05 q(1-q) charged on every market, also those that were fee-free then. Resolution can come after the closing time (UMA), so capital is locked longer than the 1-day bar: the Sharpe is per snapshot day, not per day of capital.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.