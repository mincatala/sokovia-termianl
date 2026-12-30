# HB7_exchange_supply_swing · Swing on BTC and ETH from coins leaving or entering exchanges (on-chain)

Run 2026-12-25T21:00:19+00:00 UTC · status **rejected** (DSR 0.29 < 0.95; PBO 0.82 > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 0.303 > 0.05)

Hypothesis: When the supply of BTC or ETH held on exchange addresses (Coin Metrics SplyExNtv) falls over L days,
the coin outperforms over the following days; when it rises, it underperforms. Position = clip(z / 2, -1, 1) with
z = -(L-day log change of exchange supply) / its trailing 365-day std, rebalanced every R days (LS), or only its long
part (LO). Data for day D is used only from the close of D+1 (published ~02:20 UTC on D+1). Net of costs and funding,
BTC and ETH equal weight, against the house exposure-matched benchmark, out of sample.

Why someone pays for it: Scan of 25 Dec (Coin Metrics community, 2014-26; discovery to 2020, confirmation 2021-26 and last 3 years):
the 7-day change in exchange supply has a stable negative IC with the next 5 days (BTC -0.063 / -0.083 / -0.077, ETH
-0.093 / -0.039 / -0.072) that is independent of 30-day momentum (correlation 0.04; partial IC BTC -0.071 / -0.078 / -0.061).
Who pays: holders who move coins to exchanges to sell (supply overhang) sell into weakness; withdrawals to self-custody
remove supply. The 30-day change mattered for ETH at 20 days. Caveat that the gate cannot remove: Coin Metrics labels
exchange addresses retroactively and history is revised ('flash' values become 'reviewed'), so the backtest uses better
labels than were known at the time; a pass would need the live register to confirm it on flash data.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.200315 |
| Return / vol (ann.) | 0.038595 / 0.192671 |
| Max drawdown | -0.25528 |
| Newey-West t | 0.564472 |
| DSR (4 trials) | 0.291991 |
| PBO | 0.82 |
| Subperiod Sharpes | [0.72025, -0.064652, -0.137909] |
| Bootstrap p | 0.302697 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-24 00:00:00; best config on it: `L7_R5_LO`. Configs tried this run: 4.

Coin Metrics community data; exchange labels are revised retroactively (see caveat), so a pass must be confirmed on live flash data. Prices = Coin Metrics daily reference rate.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.