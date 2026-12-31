# HB14_energy_index_roll · Front-running the commodity-index roll in energy: long the second contract, short the first, in the first business days of each month

Run 2026-12-25T22:32:21+00:00 UTC · status **rejected** (DSR 0.88 < 0.95)

Hypothesis: Commodity index funds (S&P GSCI, Bloomberg Commodity) roll their energy positions from the first to the second
contract on fixed days (5th-9th business day). The front contract cheapens against the second around the start of
the roll. Holding long C2 / short C1 (log spread) from the close of business day L to the close of business day H
each month earns a positive return net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.503682 |
| Return / vol (ann.) | 0.013997 / 0.027789 |
| Max drawdown | -0.042986 |
| Newey-West t | 2.389443 |
| DSR (4 trials) | 0.884588 |
| PBO | 0.2975 |
| Subperiod Sharpes | [0.943915, 0.358192, 0.41205] |
| Bootstrap p | 0.016983 |
| Placebo p | 0.003322 |
| Holdout | — |

Research sample ends 2023-04-06 22:00:00; best config on it: `BD3-6_wti`. Configs tried this run: 4.

EIA daily settlements of NYMEX contracts 1-2; business days 2-9 avoid contract changes. Data end Apr 2024.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.