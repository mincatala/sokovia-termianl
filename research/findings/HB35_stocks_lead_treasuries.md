# HB35_stocks_lead_treasuries · Stocks lead Treasuries by a day: a rise in equities today predicts a rise in Treasury ETFs tomorrow

Run 2026-12-26T09:01:10+00:00 UTC · status **rejected** (DSR 0.58 < 0.95; PBO 0.61 > 0.3; bootstrap p 0.111 > 0.05)

Hypothesis: On risk-on days Treasuries are sold with equities' rise; dealers and risk-parity books absorb the flow and part of
the bond move unwinds the next day. Found by the data-first scan of 26 Dec 2026: SPY(t) vs IEF(t+1) corr +0.07, +0.10, +0.02,
+0.14, +0.05 in 2004-09, 2010-14, 2015-19, 2020-22, 2023-25 (2026 not looked at). Hold IEF/TLT tomorrow in the sign of today's
SPY return.

Why someone pays for it: 

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.282632 |
| Return / vol (ann.) | 0.032768 / 0.115938 |
| Max drawdown | -0.343561 |
| Newey-West t | 1.388509 |
| DSR (4 trials) | 0.58041 |
| PBO | 0.6115 |
| Subperiod Sharpes | [0.26723, 0.727737, 0.088054] |
| Bootstrap p | 0.110889 |
| Placebo p | 0.023256 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `TLT_1sd`. Configs tried this run: 4.

IEF/TLT next day in the sign of today's SPY return.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.