# H24_term_premium_yield_shock · A sharp 10y rise driven by term premium hurts stocks over the next month (Morgan Stanley framework)

Run 2026-12-24T13:22:28+00:00 UTC · status **rejected** (DSR 0.49 < 0.95; bootstrap p 0.245 > 0.05; placebo p 0.375 > 0.05)

Hypothesis: When the 10-year Treasury yield has risen more than k standard deviations over 20 trading days and at least half
of that rise is term premium (Kim-Wright), holding half the usual S&P 500 exposure for the next 20 days beats holding
full exposure, measured against buy and hold scaled by the strategy's own past exposure, net of costs, out of sample.

Why someone pays for it: Morgan Stanley Cross-Asset Strategy (Impact of Higher Yields on Growth and Equities, Sep 2026): a yield rise hurts
equities only when the term premium drives it (it raises the discount rate without better growth); rises from growth
or inflation expectations leave valuations intact. Payer: investors who treat every yield rise alike.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.108831 |
| Return / vol (ann.) | 0.004163 / 0.038248 |
| Max drawdown | -0.100161 |
| Newey-West t | 0.552612 |
| DSR (2 trials) | 0.485537 |
| PBO | 0.165 |
| Subperiod Sharpes | [0.11589, 0.181789, 0.108618] |
| Bootstrap p | 0.244755 |
| Placebo p | 0.375415 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `k1.5`. Configs tried this run: 2.

Trigger episodes (starts): k1.5 64, k2.0 29. Term premium assumed known 7 days after its date.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.