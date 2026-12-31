# Edge board · 22 · Frozen spec: the volatility traffic light (24 Dec 2026)

From 21-economics, 21-model and 21-biases. Registered as `H39_vol_light` before any data is touched. Not investment advice.

## Priors (the board)
Economics ~10 %, red team ~5 % that the light predicts returns beyond «hold less SVXY when vol is high». Expected
real part: the curve slope TS = ln(VIX3M/VIX) as the carry of short vol (placebo p 0.047 already). Gold: no payer
by state (expect zero slopes). Long VIX in crashes: we are the payer; 1-3 day forced-flow drift at most.

## Model (21-model, with three changes forced by data)
Y = X B + E per asset, i = SVXY (×0.5 before 27 Feb 2018 + post-2018 dummy), GLD, VIXM; excess over DTB3; log
returns from close t+1 over h = 1 and 5 days (the day t → t+1 is skipped: 16:00 vs 16:15; lag-0 run as diagnostic).
X = [1, D2018, TS, VRP, LV, TR, RY, EV], expanding z-scores. TS = ln(VIX3M/VIX), VRP = VIX − 21-day SPY realised vol,
LV = ln VIX, TR = SPY 63-day return, RY = 21-day change in DFII10 (lagged one more day), EV = a CPI or payroll
release inside the next h days.
Changes: (1) **EV has no FOMC days** (not in our data); (2) **no Hodrick SEs**: Newey-West (7 lags h=1, 10 lags h=5)
plus the five non-overlapping weekday subsamples for h=5; (3) **moving-block bootstrap 2,000 draws** (block 20) for
slope p-values instead of 5,000.
Configs: A continuous, B state means (R: TS < 0; G: TS ≥ 0 and VIX < expanding 80th pct; A: rest), C = A + TS×1[TS<0].
Discovery Oct 2011-2018, confirmation 2019+ (frozen end-2018 coefficients and expanding).
Tests: Holm over 18 one-sided slope tests (signs: SVXY +TS +VRP +TR; VIXM −; GLD 0), OOS R² vs expanding mean
(Clark-West), BH q 0.10 over 6 cells. Kill test: same regressions on r / σ̂ (σ̂ = 21-day realised vol forecast by
HAR + VIX for SVXY and VIXM, 63-day vol for GLD). Bias checks: drop 5-6 Feb 2018 and Mar 2020; controls on/off
(state slope shrinking > 50 % with TR and realised vol = confounded); lag 0 vs lag 1.

## The light (strategy, gated)
Monthly, data to that date only: μ̂ = x'B̂ (expanding, h = 5), σ̂ as above; hold argmax μ̂/σ̂ if μ̂ beats the
round-trip cost (2 × 5 bp per 5 days), else cash. Green SVXY, amber GLD, red VIXM. 10 % vol target, no leverage.
3 configs = 3 trials. Benchmark reported: H33's rule (vol target 10 %, exit when VIX ≥ VIX3M).

## Kill (any one)
A state slope against its sign in confirmation; SVXY OOS R² ≤ 0 at both horizons; the effect only in the skipped
day; TS/VRP not significant on r/σ̂ (then it is sizing); OOS Sharpe not above H33 at the same vol target.
