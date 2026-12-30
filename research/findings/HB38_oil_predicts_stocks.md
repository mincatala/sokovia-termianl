# HB38_oil_predicts_stocks · Oil predicts stocks with a lag: a rise in oil last month predicts lower equity returns next month

Run 2026-12-26T09:07:18+00:00 UTC · status **rejected** (DSR 0.25 < 0.95; bootstrap p 0.344 > 0.05; placebo p 0.269 > 0.05)

Hypothesis: An oil price rise is a cost shock for most of the economy, but investors underreact to its effect on
earnings, which reaches prices over the following weeks (Driesprong, Jacobsen and Maat 2008, JFE: monthly oil changes
predict negative stock returns in most markets, gradual information diffusion). Hold the S&P 500 next month against the
sign of last month's (or last 3 months') WTI change.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.077986 |
| Return / vol (ann.) | 0.007556 / 0.09689 |
| Max drawdown | -0.429492 |
| Newey-West t | 0.436352 |
| DSR (4 trials) | 0.25159 |
| PBO | 0.159 |
| Subperiod Sharpes | [-0.281627, 0.450322, 0.214763] |
| Bootstrap p | 0.343656 |
| Placebo p | 0.269103 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `lb1_lf`. Configs tried this run: 4.

WTI month-end log change; S&P 500 next month.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.