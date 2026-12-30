# HC4_cta_spx · The terminal's CTA (Nomura-style trend) on the S&P, with and without the crash-macro filter

Run 2026-12-30T17:33:09+00:00 UTC · status **rejected** (DSR 0.05 < 0.95; PBO 0.86 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.820 > 0.05; placebo p 0.791 > 0.05)

Hypothesis: Pau's CTA (index.html ctaSig, CTA_WX): signal = sum over 21/42/63/126/252 days of w_L x clip(ln(P/P_L) / (sd63 x sqrt L), -1, 1),
weights .10/.12/.14/.18/.46. Position in SPY = signal x 10 % / 63-day vol, capped at 2, decided at the close, held from the
next bar. Arms: pure (long and short); long-only (signal clipped at 0); macro (shorts only while the backdrop is fragile as
in HC3: curve inverted in the last 24 months, claims +15 % in 13 weeks or BAA +0.35 pp in 63 days). It beats SPY held at
the rule's own past average net exposure, net of costs, out of sample.

Why someone pays for it: Trend following on equity indices; crisis alpha in long bear markets. Edge board 15: this model tracks DBMF
(daily corr 0.54). Prior ~10 %: H7, HC3 and H18 failed.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.173974 |
| Return / vol (ann.) | -0.016304 / 0.093716 |
| Max drawdown | -0.485947 |
| Newey-West t | -0.908324 |
| DSR (3 trials) | 0.052319 |
| PBO | 0.86 |
| Subperiod Sharpes | [-0.092373, -0.164047, -0.300544] |
| Bootstrap p | 0.82018 |
| Placebo p | 0.790698 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `macro`. Configs tried this run: 3.

Raw net results, full sample (holdout included): pure: CAGR 3.0%, Sharpe 0.43, max DD -17%, avg exposure 0.43; longonly: CAGR 3.7%, Sharpe 0.58, max DD -16%, avg exposure 0.47; macro: CAGR 3.2%, Sharpe 0.47, max DD -17%, avg exposure 0.44; SPY held: CAGR 10.6%, Sharpe 0.63, max DD -55%, avg exposure 1.00. Bear markets (peak to trough): pure: 2008 +4%, 2020 -7%, 2022 -5%, 2018Q4 -5%, 2025 -3%; longonly: 2008 -3%, 2020 -8%, 2022 -5%, 2018Q4 -8%, 2025 -4%; macro: 2008 +4%, 2020 -7%, 2022 -7%, 2018Q4 -5%, 2025 -3%; SPY: 2008 -55%, 2020 -33%, 2022 -24%, 2018Q4 -19%, 2025 -19%. Average SPY weight: pure 0.43, share of days short 20%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.