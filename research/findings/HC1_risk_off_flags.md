# HC1_risk_off_flags · Cut S&P exposure while the crash-size flags are on (VIX backwardation, claims spike, credit widening)

Run 2026-12-30T17:28:27+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.78 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.973 > 0.05; placebo p 0.575 > 0.05)

Hypothesis: House of Arbitrage library, tested as a theory check on 30 Dec 2026 (edge board 26): VIX above VIX3M,
the 4-week average of initial claims up more than 15 % in 13 weeks, and the BAA-10y spread up 0.35 pp in 63 days
mark larger S&P drawdowns ahead. Rule: hold SPY at 1, cut to 0.5 or 0 while any flag of the set is on, back to 1
when all are off. It beats SPY held at the rule's own past average exposure, net of costs, out of sample.

Why someone pays for it: What CTAs and risk-parity funds do: cut gross when risk jumps. Payer: none, a risk-timing rule. The theory
check found the flags predict the size of moves, not lower returns (forward returns were higher with them on), so
the prior is low (~10 %). H32 (variance-scaled SPY) was already rejected.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.474605 |
| Return / vol (ann.) | -0.046893 / 0.098804 |
| Max drawdown | -0.48407 |
| Newey-West t | -2.0121 |
| DSR (6 trials) | 0.001838 |
| PBO | 0.7775 |
| Subperiod Sharpes | [-0.870901, -0.154584, -0.795287] |
| Bootstrap p | 0.973027 |
| Placebo p | 0.574751 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `vix_claims_cut1.0`. Configs tried this run: 6.

Raw net results, full sample (holdout included): vix_cut0.5: CAGR 9.6%, Sharpe 0.67, max DD -44%, avg exposure 0.95; vix_cut1.0: CAGR 7.7%, Sharpe 0.60, max DD -38%, avg exposure 0.89; vix_claims_cut0.5: CAGR 9.8%, Sharpe 0.70, max DD -39%, avg exposure 0.93; vix_claims_cut1.0: CAGR 8.1%, Sharpe 0.65, max DD -34%, avg exposure 0.87; vix_claims_credit_cut0.5: CAGR 9.4%, Sharpe 0.69, max DD -35%, avg exposure 0.91; vix_claims_credit_cut1.0: CAGR 7.3%, Sharpe 0.63, max DD -36%, avg exposure 0.81; SPY held: CAGR 11.0%, Sharpe 0.64, max DD -55%, avg exposure 1.00. Bear markets (peak to trough): vix_cut0.5: 2008 -44%, 2020 -21%, 2022 -29%, 2018Q4 -17%, 2025 -15%; vix_cut1.0: 2008 -33%, 2020 -7%, 2022 -34%, 2018Q4 -16%, 2025 -11%; vix_claims_cut0.5: 2008 -38%, 2020 -21%, 2022 -29%, 2018Q4 -17%, 2025 -15%; vix_claims_cut1.0: 2008 -19%, 2020 -7%, 2022 -34%, 2018Q4 -16%, 2025 -11%; vix_claims_credit_cut0.5: 2008 -34%, 2020 -21%, 2022 -30%, 2018Q4 -15%, 2025 -15%; vix_claims_credit_cut1.0: 2008 -7%, 2020 -7%, 2022 -35%, 2018Q4 -12%, 2025 -11%; SPY: 2008 -55%, 2020 -33%, 2022 -24%, 2018Q4 -19%, 2025 -19%.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.