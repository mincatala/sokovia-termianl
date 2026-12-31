# HB60_foreign_official_selling · Foreign official selling: falling Fed custody holdings for foreign central banks predict higher Treasury yields

Run 2026-12-26T10:28:45+00:00 UTC · status **rejected** (DSR 0.44 < 0.95; bootstrap p 0.188 > 0.05; placebo p 0.056 > 0.05)

Hypothesis: Foreign central banks sell Treasuries when they defend their currencies or need dollars (China 2015-16, Japan
2022, 2024), and those sales come in waves lasting weeks, regardless of price. The Fed's weekly H.4.1 reports marketable
Treasuries held in custody for foreign official accounts (FRED WMTSECL1, face value, released Thursday 16:30 ET). If the
selling is persistent and not fully priced on release, a falling 4-week change predicts falling Treasury prices over the
next weeks, and a rising one (reserve accumulation) predicts rising prices.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.271253 |
| Return / vol (ann.) | 0.011394 / 0.042007 |
| Max drawdown | -0.080649 |
| Newey-West t | 0.907061 |
| DSR (4 trials) | 0.439466 |
| PBO | 0.182 |
| Subperiod Sharpes | [0.318249, 0.31137, 0.234139] |
| Bootstrap p | 0.187812 |
| Placebo p | 0.056478 |
| Holdout | — |

Research sample ends 2025-12-22 21:00:00; best config on it: `5y_A`. Configs tried this run: 4.

Duration signed by the 4-week change in Fed custody holdings for foreign official accounts.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.