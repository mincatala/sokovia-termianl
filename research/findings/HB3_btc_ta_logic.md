# HB3_btc_ta_logic · BTC intraday rules from classic indicators: momentum when trending, reversion in a range

Run 2026-12-25T20:37:53+00:00 UTC · status **rejected** (DSR 0.26 < 0.95; bootstrap p 0.230 > 0.05)

Hypothesis: On Binance BTCUSDT 1 h: (M) momentum: long when RSI14 > 70, the close is above the session VWAP (from 00:00 UTC)
and the MACD(12,26,9) histogram is positive (short in the mirror case), held H hours from the last trigger;
(R) reversion: when ADX14 < 20 (no trend), short when the 20-bar Bollinger z > 2 and long when < -2, held until z
crosses 0 or H hours; (MR) M only when ADX14 > 25, R only when ADX14 < 20. At least one logic earns a positive return
net of taker costs and funding after removing its own past average net exposure times BTC, out of sample.

Why someone pays for it: Scan of 25 Dec (30 indicators, 2020-22 / 2023-26 / last 3 years): every indicator carries the same
information, the recent move. In ranks they all point to reversion (IC -0.02 to -0.06, stable); in dollars the most
overbought decile kept rising over 4-8 h in 2020-24 (momentum in the tails) but not in 2025-26. Rules that take
momentum only in the tails and reversion only in quiet ranges try to use both. Who pays: late chasers in breakouts
(M), impatient sellers or buyers in a range (R). Prior is low: the 2025-26 deciles are flat.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | 0.368098 |
| Return / vol (ann.) | 0.111543 / 0.303024 |
| Max drawdown | -0.409033 |
| Newey-West t | 0.703842 |
| DSR (4 trials) | 0.25813 |
| PBO | 0.0 |
| Subperiod Sharpes | [1.585355, 0.068531, -0.841829] |
| Bootstrap p | 0.22977 |
| Placebo p | 0.006645 |
| Holdout | — |

Research sample ends 2025-12-23 23:00:00; best config on it: `M_H8`. Configs tried this run: 4.

Rules fixed before the test; taker execution at the next open; funding at each settlement.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.