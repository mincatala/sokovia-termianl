# HB18_euro_front_end_trend · Euro front-end trend: the HB13 rule, unchanged, on the euro-area AAA 2-year yield

Run 2026-12-25T22:42:53+00:00 UTC · status **rejected** (DSR 0.13 < 0.95; PBO 0.94 > 0.3; OOS Sharpe <= 0; bootstrap p 0.513 > 0.05)

Hypothesis: HB13 passed the gate in US Treasuries: holding the 2-year bond only when its trailing excess return is
positive (rates trending down) earns a positive excess return, because central-bank cycles are gradual and the market
underprices their persistence. The same rule, with the same 4 configurations and no change, on the ECB's euro-area AAA
2-year par yield earns a positive excess return over 3-month cash, net of costs.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.024475 |
| Return / vol (ann.) | -0.000149 / 0.006083 |
| Max drawdown | -0.029878 |
| Newey-West t | -0.08222 |
| DSR (4 trials) | 0.126948 |
| PBO | 0.943 |
| Subperiod Sharpes | [0.337621, -1.443133, 0.274729] |
| Bootstrap p | 0.513487 |
| Placebo p | 0.026578 |
| Holdout | — |

Research sample ends 2025-12-24 09:00:00; best config on it: `L6_LF`. Configs tried this run: 4.

Par-bond 2-year excess returns rebuilt from the ECB AAA curve (model returns, not traded prices).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.