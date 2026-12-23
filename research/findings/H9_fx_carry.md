# H9_fx_carry · Currency carry: long high-rate, short low-rate currencies

Run 2026-12-23T20:48:35+00:00 UTC · status **rejected** (DSR 0.15 < 0.95; PBO 0.65 > 0.3; OOS Sharpe <= 0; bootstrap p 0.490 > 0.05; placebo p 0.056 > 0.05)

Hypothesis: Among USD, EUR, JPY, GBP, CHF, CAD and AUD, holding the currencies with the highest 3-month interest rate
against those with the lowest (rates as published, 45 days late) earns the rate differential plus spot changes that
do not undo it, net of costs, out of sample. Variants: 1 or 2 per leg, with or without a 3-month trend filter.

Why someone pays for it: Uncovered interest parity fails: high-rate currencies do not depreciate enough. Carry pays for crash risk
(Brunnermeier, Nagel, Pedersen 2008; Lustig-Verdelhan 2007); the trend filter is a known way to dodge the crashes.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.000799 |
| Return / vol (ann.) | -7.4e-05 / 0.092676 |
| Max drawdown | -0.354856 |
| Newey-West t | -0.003304 |
| DSR (4 trials) | 0.145641 |
| PBO | 0.649 |
| Subperiod Sharpes | [0.156567, -0.418916, 0.190774] |
| Bootstrap p | 0.48951 |
| Placebo p | 0.056478 |
| Holdout | — |

Research sample ends 2025-12-23 22:00:00; best config on it: `n1_trend`. Configs tried this run: 4.

Returns include the 3-month rate differential vs USD day by day; rates are OECD monthly averages known 45 days late.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.