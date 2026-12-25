# HB13_front_end_trend · Front-end Treasury trend: hold the 2-year note in the direction of its past 6- or 12-month excess return

Run 2026-12-25T22:22:23+00:00 UTC · status **passed**

Hypothesis: The 2-year Treasury's excess return over 3-month bills is positively autocorrelated at 6-12 months: each
month, holding a 2-year par bond (ZT futures in practice) long when its past 6- or 12-month excess return is positive
and short (or flat) when negative earns more than holding it, net of 1 bp per side.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.602431 |
| Return / vol (ann.) | 0.004921 / 0.008169 |
| Max drawdown | -0.023922 |
| Newey-West t | 3.026799 |
| DSR (4 trials) | 0.954703 |
| PBO | 0.0495 |
| Subperiod Sharpes | [0.892381, -0.098229, 0.723056] |
| Bootstrap p | 0.007992 |
| Placebo p | 0.003322 |
| Holdout | {'sharpe_ann': 0.920518, 'T': 250, 'from': '2025-12-22 21:00:00'} |

Research sample ends 2025-12-22 21:00:00; best config on it: `L12_LF`. Configs tried this run: 4.

Par-bond 2-year excess returns rebuilt from FRED constant-maturity yields (model returns, not traded prices).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.