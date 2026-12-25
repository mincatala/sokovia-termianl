# H10_polymarket_macro · Sokovia release forecasts beat Polymarket's US macro bucket prices

Run 2026-12-24T11:00:59+00:00 UTC · status **rejected** (DSR 0.04 < 0.95; PBO 0.49 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.814 > 0.05)

Hypothesis: On Polymarket's US release markets (CPI m/m, CPI y/y, core CPI m/m and y/y, nonfarm payrolls,
unemployment rate), the probability that Sokovia's release models give each bucket, built point in time, differs
from the market price by enough that buying the underpriced side (Yes or No) a fixed time before the release and
holding to resolution earns money net of costs, out of sample, on a $200 bankroll.

Why someone pays for it: Who pays: retail bettors on Polymarket who anchor on round numbers, the last print or headlines, in
markets too small for professional macro desks to arbitrage against the inflation swaps and the Bloomberg consensus.
If prices are already close to the consensus distribution, nobody pays and the test should fail: Sokovia's
release models are mostly grade B/C against a naive benchmark, and consensus is hard to beat (Knotek & Zaman).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.505183 |
| Return / vol (ann.) | -0.315683 / 0.624888 |
| Max drawdown | -0.601937 |
| Newey-West t | -0.673284 |
| DSR (8 trials) | 0.038281 |
| PBO | 0.485714 |
| Subperiod Sharpes | [-0.757745, -0.196065, -0.856738] |
| Bootstrap p | 0.814186 |
| Placebo p | 0.043189 |
| Holdout | — |

Research sample ends 2026-06-13 00:00:00; best config on it: `h24_edge0.05_empirical`. Configs tried this run: 8.

Buckets priced at the decision (h 24): 721 markets, 62 release days, 08 Mar 2024 → 10 Dec 2026.
Brier Sokovia 0.1099 vs Polymarket 0.0933; log loss 0.356 vs 0.301 (lower is better).
By family (Brier Sokovia, Brier market, n): core_mom (0.086, 0.079, 45); core_yoy (0.0741, 0.0775, 60); cpi_mom (0.1272, 0.0739, 147); cpi_yoy (0.0877, 0.0577, 168); nfp (0.1394, 0.1475, 151); ur (0.1094, 0.108, 150).

$200 simulated, compounding, quarter Kelly, 2 cents cost per share (whole sample, research + holdout):

| Config | Bets | Hit | Final $ | Max DD |
|---|---|---|---|---|
| `h24_edge0.05_normal` | 397 | 39% | 106 | -64% |
| `h24_edge0.05_empirical` | 371 | 43% | 246 | -60% |
| `h24_edge0.10_normal` | 259 | 39% | 134 | -69% |
| `h24_edge0.10_empirical` | 242 | 40% | 170 | -68% |
| `h72_edge0.05_normal` | 296 | 37% | 107 | -59% |
| `h72_edge0.05_empirical` | 272 | 42% | 135 | -63% |
| `h72_edge0.10_normal` | 182 | 40% | 153 | -54% |
| `h72_edge0.10_empirical` | 178 | 39% | 122 | -60% |

Caveats: claims and pre-2022 ADP are today's vintage (small seasonal revisions); prices are 12-hour buckets (the only resolution Polymarket keeps for old markets), counted only once their bucket ended; a 2-cent cost is optimistic for thin buckets.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.