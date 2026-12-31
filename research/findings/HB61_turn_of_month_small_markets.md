# HB61_turn_of_month_small_markets · Turn of the month in small and illiquid equity markets: hold an equal-weight basket only around the month change

Run 2026-12-26T10:37:21+00:00 UTC · status **rejected** (DSR 0.34 < 0.95; PBO 0.39 > 0.3; bootstrap p 0.227 > 0.05)

Hypothesis: Monthly money (payroll savings plans, pension contributions, monthly fund subscriptions, remittance-funded
saving in emerging markets) reaches equity markets at the turn of the month. In small, illiquid markets there is little
arbitrage capital to absorb it, so prices rise on the last trading day and the first days of the month (McConnell and Xu
2008 find the turn-of-month effect in most countries). A scan of 54 less liquid assets on 26 Dec 2026 found the strongest
calendar patterns in Philippines and EM small caps at the turn of the month; to avoid picking winners, the test uses the
whole pre-defined basket, not the best ETFs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.153403 |
| Return / vol (ann.) | 0.013203 / 0.086068 |
| Max drawdown | -0.20275 |
| Newey-West t | 0.690173 |
| DSR (4 trials) | 0.343287 |
| PBO | 0.3935 |
| Subperiod Sharpes | [0.400721, -0.318881, 0.186571] |
| Bootstrap p | 0.226773 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `em_TOM`. Configs tried this run: 4.

Equal-weight EM/small-country (and small-cap) ETF basket at the turn of the month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.