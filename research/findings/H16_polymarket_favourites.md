# H16_polymarket_favourites · Polymarket underprices the favourite the day before a scheduled macro outcome

Run 2026-12-24T11:25:15+00:00 UTC · status **rejected** (DSR 0.25 < 0.95; OOS Sharpe <= 0; bootstrap p 0.626 > 0.05)

Hypothesis: On scheduled, objectively resolved macro markets, the leading outcome is priced below its true probability
the day before resolution: buying Yes on every bucket priced between a lower bound and 0.97 at 12:00 UTC the day
before (decision day for central banks) earns money net of costs. Tested only on markets never used in H10-H15:
non-US central bank decisions (ECB, Bank of England, Bank of Japan, Bank of Canada, RBA, RBNZ, Banxico, Brazil,
Colombia, Korea, Israel, Russia, India, South Africa, PBoC) and non-US inflation and GDP markets.

Why someone pays for it: Capital is locked until resolution and a favourite pays little, so few bettors bid it up to fair value; a
near-certain contract at 0.92 the day before pays 8 % in a day. Seen after the fact in H10's data (favourites > 0.6 won
0.87 vs 0.78 priced, 23 cases) and in H15 (the futures were more certain than Polymarket on all three bets): that is why
it is tested only on markets not looked at before.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.156823 |
| Return / vol (ann.) | -0.006189 / 0.039463 |
| Max drawdown | -0.028815 |
| Newey-West t | -0.129355 |
| DSR (2 trials) | 0.252361 |
| PBO | 0.028571 |
| Subperiod Sharpes | [4.402974, -2.042082, 4.102696] |
| Bootstrap p | 0.626374 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-25 00:00:00; best config on it: `lo0.75`. Configs tried this run: 2.

176 events, 821 buckets, 27 series, 11 Dec 2024 → 22 Dec 2026.

| Yes price | Buckets | Mean price | Won |
|---|---|---|---|
| 0.00-0.05 | 468 | 0.008 | 0.013 |
| 0.05-0.15 | 86 | 0.094 | 0.081 |
| 0.15-0.30 | 56 | 0.220 | 0.250 |
| 0.30-0.60 | 77 | 0.427 | 0.390 |
| 0.60-0.75 | 22 | 0.667 | 0.455 |
| 0.75-0.90 | 24 | 0.837 | 0.750 |
| 0.90-0.97 | 24 | 0.944 | 0.958 |
| 0.97-1.01 | 64 | 0.988 | 0.984 |

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `lo0.60` | 71 | 72% | 139 | -34% |
| `lo0.75` | 49 | 84% | 176 | -16% |

The tables cover the holdout too. Prices are last-trade 12-hour buckets: an executable check on live books is needed before anything else.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.