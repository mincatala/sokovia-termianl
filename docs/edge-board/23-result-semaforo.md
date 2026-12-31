# Edge board · 23 · Result: the volatility traffic light (24 Dec 2026)

Spec 22, code `research/sokoresearch/semaforo.py`, tables `research/findings/_semaforo_model.md`, gate
`research/findings/H39_vol_light.md`. Not investment advice.

## Linear model (discovery 2011-2018, confirmation 2019+)
* **No state variable predicts next returns once the 16:00/16:15 day is skipped.** TS, VRP and SPY trend: every one
  of the 18 signed tests has Holm p = 1.00; the largest is SVXY on TS at 1 day, +8.9 bp per sd (t 0.9, boot p 0.18).
  Signs flip between discovery and confirmation for several cells (SVXY TS at 5 days −2.5 bp → +53.5 bp).
* **Out-of-sample R² is negative in all 6 cells**, pseudo-OOS and confirmation (SVXY 5 days −6.1 % / −4.4 %).
* **Lag 0 (not tradable) vs lag 1:** SVXY on TS is +18.6 bp, t 1.9 on the same-day return and +8.9 bp, t 0.9 one day
  later. What looked like curve information is mostly the 15 minutes in which the VIX sees futures after the ETF close.
* Vol-scaled returns (kill test): nothing significant, so there is no return predictability beyond sizing.
* Controls: removing SPY trend, real yields and release days does not create a state effect (no confounder hiding one).
  The only regressor with |t| > 2 in discovery is the control **EV** (a CPI or payroll release in the window): SVXY
  +37 bp a day (t 2.3), VIXM −25 bp; it fades in confirmation (+10 bp, t 0.5). Vol sellers were paid for event
  risk to 2018; not since.
* Gold: no state effect (as the board expected); amber has no economic reason by state.

## The light (gated, H39)
Rejected: OOS Sharpe −0.10, DSR 0.12, PBO 0.65, placebo p 0.65. Full sample 0-1 %/yr, max DD −44/−50 %, Feb 2018
−28 % (the light was green into it). It held SVXY ~47-51 % of days, gold 16-20 %, VIXM 6-8 %, cash 10-15 %.

## By-product
H33's rule with the same one-day skip falls from 6.3 %/yr, max DD −18 % (same-close execution) to 4.0 %/yr, max DD
−27 %. Part of the curve exit's value is the same 15-minute timing gap: live, the exit must be decided from the VIX
and VIX3M at ~15:55 New York, and the backtest that matches that is between the two.

## Kill rules (22) → all triggered
Sign flips in confirmation, SVXY OOS R² ≤ 0 at both horizons, the effect sits in the skipped day, nothing on
vol-scaled returns, OOS Sharpe not above H33.
