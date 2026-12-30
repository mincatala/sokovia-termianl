# HB6_alt_continuation · Continuation rules found on BTC, applied unchanged to five other perps (fresh data)

Run 2026-12-25T20:53:37+00:00 UTC · status **rejected** (DSR 0.16 < 0.95; PBO 0.48 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.702 > 0.05)

Hypothesis: The two BTC continuation rules with real timing (placebo p < 0.01 on BTC) earn a positive return net of
costs and funding on ETH, SOL, XRP, BNB and DOGE perpetuals (Binance, 1 h, 2020-2026), equal-weighted, with every
parameter frozen as on BTC: (M_H8) HB3's momentum rule (RSI14 > 70, close above the session VWAP from 00:00 UTC, MACD
histogram > 0, mirror for shorts, held 8 h from the last trigger); (NYD) HB5's down-only rule (short at the next open if
the close of a 10-13 ET bar is more than 2 sigma below the 09:00 ET open, cover at the 16:00 ET open, weekdays).

Why someone pays for it: Both rules were chosen after looking at BTC 2020-26, so BTC can no longer test them. These five coins were not
looked at for either rule: if continuation in the tails is a real behaviour (late chasers in breakouts, stop-outs and
liquidations of dip buyers during US hours), it should appear in other liquid perps too; if it was BTC noise, it will
not. Who pays: late chasers (M_H8), leveraged dip buyers stopped out into the NY close (NYD).

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.245597 |
| Return / vol (ann.) | -0.083889 / 0.341574 |
| Max drawdown | -0.519206 |
| Newey-West t | -0.496279 |
| DSR (2 trials) | 0.16325 |
| PBO | 0.479 |
| Subperiod Sharpes | [-0.191943, -0.810715, 0.171576] |
| Bootstrap p | 0.702298 |
| Placebo p | 0.013289 |
| Holdout | — |

Research sample ends 2025-11-30 23:00:00; best config on it: `M_H8`. Configs tried this run: 2.

Rules and parameters frozen exactly as on BTC (HB3 M_H8, HB5 down-only 2 sigma); five coins equal weight.

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.