# H15_polymarket_fed_vs_futures · Fed funds futures price FOMC decisions better than Polymarket

Run 2026-12-24T11:17:05+00:00 UTC · status **rejected** (DSR 0.76 < 0.95; PBO nan > 0.3; fewer than 2 of 3 subperiods positive; bootstrap p 1.000 > 0.05)

Hypothesis: On the morning of each FOMC decision (12:00 UTC), the decision probabilities implied by the front fed funds
future (CBOT ZQ, last close known) differ from Polymarket's bucket prices, and buying the side the futures favour by more
than the edge earns money net of costs.

Why someone pays for it: Fed funds futures are the professional market (CME FedWatch method). Polymarket's crowd may lean on headlines
or Fed-speak. Who pays: Polymarket bettors on the wrong side of the futures. Prior: weak, the Fed markets trade hundreds of
millions of dollars and should be arbitraged.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.857269 |
| Return / vol (ann.) | 0.001731 / 0.00202 |
| Max drawdown | 0.0 |
| Newey-West t | 0.0 |
| DSR (2 trials) | 0.756897 |
| PBO | None |
| Subperiod Sharpes | [0.0, 0.0, 0.0] |
| Bootstrap p | 1.0 |
| Placebo p | — |
| Holdout | — |

Research sample ends 2026-06-12 00:00:00; best config on it: `edge0.03`. Configs tried this run: 2.

14 meetings, 46 buckets. Brier futures-implied 0.0084 vs Polymarket 0.0098.

| Config | Bets | Hit | Final $ |
|---|---|---|---|
| `edge0.03` | 3 | 100% | 204 |
| `edge0.05` | 0 | 0% | 200 |

With so few meetings the bootstrap cannot pass (it needs 30); read this as a diagnostic. The table covers the holdout.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.