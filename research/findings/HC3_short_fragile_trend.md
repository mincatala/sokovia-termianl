# HC3_short_fragile_trend · CTA-style short: fragile macro plus price below its 200-day average, with and without a stop

Run 2026-12-30T17:28:34+00:00 UTC · status **rejected** (DSR 0.01 < 0.95; PBO 0.75 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.884 > 0.05; placebo p 0.442 > 0.05)

Hypothesis: How funds go short without knowing the top: macro says the backdrop is fragile, price confirms. Fragile =
10y-3m curve inverted at any time in the last 24 months, or claims 4-week average up > 15 % in 13 weeks, or BAA-10y
up 0.35 pp in 63 days. Confirmation = SPY below its 200-day average (previous close). Rule: long SPY 1 otherwise;
flat (0) or short (-1) while both hold; optional stop: a short is closed when SPY closes 5 % above its entry and is
not reopened until the confirmation resets. The macro filter adds to the plain 200-day rule, and the rule beats SPY
held at the same average net exposure, net of costs, out of sample.

Why someone pays for it: Trend following pays in long bear markets (crisis alpha) and loses in V-shaped corrections; the macro
filter is meant to keep it out of the false breaks that come without a recession. Payer: slow, benchmarked investors.
Prior ~10 %: H7 (multi-asset trend) and H18 came close but failed.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.225621 |
| Return / vol (ann.) | -0.038838 / 0.172137 |
| Max drawdown | -0.754466 |
| Newey-West t | -1.164238 |
| DSR (6 trials) | 0.010937 |
| PBO | 0.747 |
| Subperiod Sharpes | [0.006532, -0.548907, -0.290847] |
| Bootstrap p | 0.884116 |
| Placebo p | 0.44186 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `macro_short_stop5`. Configs tried this run: 6.

Raw net results, full sample (holdout included): macro_flat: CAGR 9.4%, Sharpe 0.74, max DD -34%, avg exposure 0.83; macro_short: CAGR 6.3%, Sharpe 0.42, max DD -48%, avg exposure 0.67; macro_short_stop5: CAGR 7.1%, Sharpe 0.46, max DD -48%, avg exposure 0.69; plain_flat: CAGR 8.3%, Sharpe 0.72, max DD -24%, avg exposure 0.77; plain_short: CAGR 3.9%, Sharpe 0.30, max DD -43%, avg exposure 0.55; plain_short_stop5: CAGR 3.9%, Sharpe 0.30, max DD -43%, avg exposure 0.55; SPY held: CAGR 10.6%, Sharpe 0.63, max DD -55%, avg exposure 1.00. Bear markets (peak to trough): macro_flat: 2008 -15%, 2020 -10%, 2022 -33%, 2018Q4 -12%, 2025 -10%; macro_short: 2008 +32%, 2020 +16%, 2022 -41%, 2018Q4 -5%, 2025 -2%; macro_short_stop5: 2008 +32%, 2020 +16%, 2022 -41%, 2018Q4 -5%, 2025 -2%; plain_flat: 2008 -15%, 2020 -10%, 2022 -14%, 2018Q4 -14%, 2025 -10%; plain_short: 2008 +32%, 2020 +16%, 2022 -5%, 2018Q4 -9%, 2025 -2%; plain_short_stop5: 2008 +32%, 2020 +16%, 2022 -5%, 2018Q4 -9%, 2025 -2%; SPY: 2008 -55%, 2020 -33%, 2022 -24%, 2018Q4 -19%, 2025 -19%. Share of days fragile: 42%; below the 200-day: 23%; both: 17%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.