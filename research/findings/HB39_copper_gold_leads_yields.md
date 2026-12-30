# HB39_copper_gold_leads_yields · Copper/gold leads the 10-year yield: a rising copper-to-gold ratio last month predicts higher yields next month

Run 2026-12-26T09:07:30+00:00 UTC · status **rejected** (DSR 0.32 < 0.95; bootstrap p 0.247 > 0.05; placebo p 0.103 > 0.05)

Hypothesis: Copper prices growth demand and gold prices fear and real-rate hedging; their ratio is a fast, market-traded
read of global growth. Bond yields reflect growth too but through slower channels (macro data releases, Fed reaction), so
the ratio's change diffuses into yields over the following weeks. Be short 10-year duration next month after the ratio
rose and long after it fell.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.154543 |
| Return / vol (ann.) | 0.010328 / 0.066831 |
| Max drawdown | -0.248513 |
| Newey-West t | 0.620974 |
| DSR (4 trials) | 0.320937 |
| PBO | 0.272 |
| Subperiod Sharpes | [0.426697, 0.51515, -0.33036] |
| Bootstrap p | 0.246753 |
| Placebo p | 0.10299 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `lb3_ls`. Configs tried this run: 4.

log(copper/gold) month-end change; 10y duration next month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.