# HC2_buy_vix_backwardation · Buy the panic: long SPY for 10-20 days after the VIX curve inverts

Run 2026-12-30T17:28:30+00:00 UTC · status **rejected** (DSR 0.50 < 0.95; PBO 0.54 > 0.3; bootstrap p 0.077 > 0.05; placebo p 0.113 > 0.05)

Hypothesis: House of Arbitrage «Guide to Volatility»: when VIX closes above VIX3M, forced de-risking overshoots and the
S&P rebounds. The theory check (edge board 26) found 20-day S&P returns of +1.4 % with the curve inverted vs +0.7 %
without. Rule: long SPY for N days after any day with VIX/VIX3M above the threshold, flat otherwise. It beats SPY
held at the same average exposure, net of costs, out of sample.

Why someone pays for it: Liquidity provision to forced sellers (vol-target funds, CTAs, risk parity, short-vol ETPs rebalancing).
Payer: the forced sellers. Prior ~15 %: a well-known pattern, and VIX closes 15 min after SPY, so the signal is used
one day later (edge board 23 showed part of such effects sits in that gap).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.306783 |
| Return / vol (ann.) | 0.029196 / 0.095169 |
| Max drawdown | -0.243764 |
| Newey-West t | 1.244605 |
| DSR (4 trials) | 0.497839 |
| PBO | 0.542 |
| Subperiod Sharpes | [0.847317, 0.17109, 0.258718] |
| Bootstrap p | 0.076923 |
| Placebo p | 0.112957 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `hold20_thr1.05`. Configs tried this run: 4.

Raw net results, full sample (holdout included): hold10_thr1.00: CAGR 3.6%, Sharpe 0.31, max DD -47%, avg exposure 0.27; hold10_thr1.05: CAGR 3.0%, Sharpe 0.29, max DD -39%, avg exposure 0.12; hold20_thr1.00: CAGR 6.0%, Sharpe 0.44, max DD -47%, avg exposure 0.38; hold20_thr1.05: CAGR 4.3%, Sharpe 0.37, max DD -39%, avg exposure 0.18; SPY held: CAGR 11.0%, Sharpe 0.64, max DD -55%, avg exposure 1.00. Bear markets (peak to trough): hold10_thr1.00: 2008 -46%, 2020 -28%, 2022 +2%, 2018Q4 -13%, 2025 -15%; hold10_thr1.05: 2008 -24%, 2020 -28%, 2022 +0%, 2018Q4 -7%, 2025 +1%; hold20_thr1.00: 2008 -46%, 2020 -33%, 2022 +1%, 2018Q4 -13%, 2025 -14%; hold20_thr1.05: 2008 -22%, 2020 -28%, 2022 +0%, 2018Q4 -6%, 2025 -10%; SPY: 2008 -55%, 2020 -33%, 2022 -24%, 2018Q4 -19%, 2025 -19%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.