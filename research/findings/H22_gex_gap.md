# H22_gex_gap · Dealer gamma decides the S&P opening gap: fade it when dealers are long gamma, follow it when short

Run 2026-12-24T12:48:13+00:00 UTC · status **rejected** (DSR 0.00 < 0.95; PBO 0.82 > 0.3; OOS Sharpe <= 0; fewer than 2 of 3 subperiods positive; bootstrap p 0.882 > 0.05; placebo p 0.581 > 0.05)

Hypothesis: When the S&P 500 opens with a gap of at least a fixed size against the previous close, the open-to-close move
depends on dealer gamma known before the open (SqueezeMetrics GEX of the previous day, z-scored on its own past):
with GEX above its rolling mean the gap tends to close (fade it), with GEX below it the gap tends to extend (follow it).
Trading that rule open to close, flat overnight, earns money net of costs out of sample.

Why someone pays for it: Option dealers delta-hedge mechanically. Long gamma, they sell rallies and buy dips, damping the day's move and
pulling price back toward where the gap started; short gamma, they hedge with the move. The one fact that already
held here (H4): GEX predicts the day's range (rank corr -0.52). H4 traded the previous day's direction open to open;
this trades the gap the market shows at the open, inside the day, which is where H4 says the effect lives.
Payer: the dealer hedging book and late intraday momentum or reversal traders.

| Out-of-sample, net of costs | |
|---|---|
| Sharpe (ann.) | -0.386124 |
| Return / vol (ann.) | -0.043462 / 0.112561 |
| Max drawdown | -0.434273 |
| Newey-West t | -1.100624 |
| DSR (8 trials) | 0.002026 |
| PBO | 0.818 |
| Subperiod Sharpes | [-0.563252, 0.449645, -1.288022] |
| Bootstrap p | 0.882118 |
| Placebo p | 0.581395 |
| Holdout | — |

Research sample ends 2025-12-23 21:00:00; best config on it: `win252_gap0.25`. Configs tried this run: 4.

2051 days with |gap| >= 0.25 % since 2011. Mean open-to-close move in the gap's direction (bp): GEX z > 0 -2.0 (n 922), GEX z <= 0 4.2 (n 1129). Positive = the gap extends. Two bars per day, so ppy = 504.

**Void run (12:47:36 UTC).** The first run used the ^GSPC official open and nearly passed (OOS Sharpe 0.80, DSR 0.92,
PBO 0.28, boot p 0.016, placebo p 0.003, 3 of 3 subperiods positive). That was an artefact: the cash index's opening
print uses the previous close for stocks that have not traded yet, so the gap looks smaller than it is and the index
"continues" it in the first minutes (78-128 bp a day in 2011-15). On SPY, a traded open, the continuation is -2 / +4 bp,
below the 4 bp round trip. The run is voided (its 4 trials still count) and rerun on SPY: rejected. Lesson: never
trade from the official open of a cash index; H4 used ^GSPC open-to-open too (rejected anyway).

Next step if promoted: terminal-organizer review (docs/RESEARCH.md §5) before anything is integrated.

Not investment advice.