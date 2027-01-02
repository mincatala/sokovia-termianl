# P42 · validation (2 Jan 2027, Pau)

Pau's P42 package (P31 Nasdaq opening 85 % + P41 Russell 15 %, daily net simulated returns 2020-01 to 2026-04) is
on his PC only (`Sokovia Datos › Models › PER VALIDAR › P42.zip`); results in `P42_validacio/` next to it.

- `python -m sokoresearch validar returns.csv --col mixA --unit bp --bench RTY.csv:close --variants mixP39,mixA,mixB,mixA08,mixA12,mixB60,mixB75 --html`
  QuantStats (full) as is and at 5/10/15/20/25 % vol (fixed size and dynamic 60-day, cap 10×) + overfitting battery.
- `python -I research/checks/p42/millores.py <P42 folder> <out>`: 33 configurations declared before running (weights,
  equal risk per leg, RTY-regime overlays, portfolio vol target with 4 windows, the 6 other Russell legs).

Result: as is Sharpe 1.17, passes 5 of 7 (fails PBO 0.64 over the 7 Russell legs and the vol-target placebo p 0.14);
DSR 0.96 counting 7 trials, below 0.70 from ~100. Best change = 10 % vol target on 250 days (Sharpe 1.35), p 0.03 uncorrected,
1.00 after ×32, PBO 0.53, placebo p 0.15, last 12 months 1.54 vs 1.58 for the model as is → no improvement validated.
