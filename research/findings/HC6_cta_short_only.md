# HC6_cta_short_only · Use the terminal's CTA only for shorts: SPY long, the CTA switched on only when it says short

Run 2026-12-30T17:39:53+00:00 UTC · status **rejected** (DSR 0.03 < 0.95; PBO 0.48 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.794 > 0.05; placebo p 0.385 > 0.05)

Hypothesis: Pau: «solo activar CTAs para cortos». Same signal and sizing as HC4 (ctaSig, 10 % vol target, cap 2), negative side
only. Arms: (a) short-only: SPY weight = min(0, CTA weight), flat otherwise; (b) overlay: SPY weight = 1 + min(0, CTA weight)
(long SPY, the CTA's shorts subtract from it, can go net short); (c) overlay with the macro filter (CTA shorts only while
the backdrop is fragile, as HC3); (d) strong-only overlay: shorts only when the signal is below -0.5. Each beats SPY held at
the rule's own past average net exposure, net of costs, out of sample.

Why someone pays for it: Trend shorts are where CTAs earn crisis alpha; their longs in equities mostly duplicate beta. Prior ~10 %: HC4's
pure and long-only arms failed, and the short side was not judged on its own.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.166167 |
| Return / vol (ann.) | -0.003638 / 0.021896 |
| Max drawdown | -0.114801 |
| Newey-West t | -0.875986 |
| DSR (4 trials) | 0.034433 |
| PBO | 0.477 |
| Subperiod Sharpes | [-0.034147, -0.307254, -0.364756] |
| Bootstrap p | 0.794206 |
| Placebo p | 0.385382 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `overlay_macro`. Configs tried this run: 4.

Raw net results, full sample (holdout included): short_only: CAGR -0.7%, Sharpe -0.23, max DD -25%, avg exposure -0.04; overlay: CAGR 10.2%, Sharpe 0.66, max DD -50%, avg exposure 0.96; overlay_macro: CAGR 10.4%, Sharpe 0.66, max DD -50%, avg exposure 0.97; overlay_strong: CAGR 10.1%, Sharpe 0.64, max DD -53%, avg exposure 0.98; SPY held: CAGR 10.6%, Sharpe 0.63, max DD -55%, avg exposure 1.00. Bear markets (peak to trough): short_only: 2008 +7%, 2020 +1%, 2022 -0%, 2018Q4 +2%, 2025 +1%; overlay: 2008 -50%, 2020 -32%, 2022 -24%, 2018Q4 -17%, 2025 -18%; overlay_macro: 2008 -50%, 2020 -32%, 2022 -25%, 2018Q4 -16%, 2025 -18%; overlay_strong: 2008 -52%, 2020 -34%, 2022 -24%, 2018Q4 -17%, 2025 -19%; SPY: 2008 -55%, 2020 -33%, 2022 -24%, 2018Q4 -19%, 2025 -19%. Share of days the CTA is short: 20%; below -0.5: 7%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.