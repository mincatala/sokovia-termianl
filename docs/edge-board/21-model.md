# Edge board · 21 · The linear model for the traffic light (econometrician, 24 Dec 2026)

Answers brief items 2-3. One registered id, three configs (A, B, C below), fixed before any data is touched. Not investment advice.

## 1. Dependent variables
Daily excess returns over the 3-month bill (FRED DTB3, known at t) for three assets, i = SVXY, GLD, VIXM:
r(i, t+1 → t+1+h), summed log returns, **h = 1 and h = 5** (h = 21 reported, not tested).
* SVXY before 27 Feb 2018 is multiplied by 0.5 (daily-reset product, so −1x → −0.5x is exact before fees); a post-2018 intercept dummy absorbs the fee/drag change. Chow test on slopes at that date.
* Long-vol leg = **VIXM** (2011+, same mid-term index family as VXZ; VXZ 2018+ only as a check). This avoids the VXZ relaunch survivorship.
* Sample: Oct 2011 (SVXY) → now. **Discovery 2011-2018** (holds Feb 2018), **confirmation 2019+** (Mar 2020, Aug 2024, Apr 2025), opened once.

## 2. Timing (16:00 vs 16:15)
VIX, VIX3M close at 16:15 ET; ETFs at 16:00. Every regressor is dated at close t; the return starts at **close t+1**. The day t → t+1 is skipped. Diagnostic only, not tradable: run the same regression on r(t → t+1). If the predictability lives only there, it is the 15-minute stale-price artefact (VIX sees SPX futures after the ETF close) and the light is dead. FRED series (real yields) are lagged one more day.

## 3. Regressors (six, standardised with expanding-window mean and sd)
State (the light): **TS** = ln(VIX3M/VIX) (carry/roll); **VRP** = VIX − 21-day SPY realised vol (premium, no estimated model so no generated-regressor problem); **LV** = ln VIX (level; the main omitted variable, because it drives both the state and the variance).
Controls (omitted-variable guards): **TR** = SPY 63-day return (market trend); **RY** = 21-day change in DFII10 (gold's real-rate driver); **EV** = 1 if a CPI, payroll or FOMC day falls inside the next h days (calendar known ahead; F3).

## 4. Matrix form
Y (T×3) = X B + E, X = [1, D2018, TS, VRP, LV, TR, RY, EV] (T×8), B̂ = (X'X)⁻¹X'Y.
Same X in every equation, so per-asset OLS equals SUR; the stack only matters for cross-equation tests. Covariance of vec(B̂) = (I₃ ⊗ (X'X)⁻¹) Ŝ (I₃ ⊗ (X'X)⁻¹), with Ŝ the Newey-West long-run covariance of the stacked scores x_t ⊗ e_t.
* **Config A (continuous):** as above. Primary.
* **Config B (state means):** r = a_G·G + a_A·A + a_R·R + controls, no constant. States from theory-fixed cuts, not fitted: R = TS < 0 (curve inverted); G = TS ≥ 0 and VIX below its expanding 80th percentile; A = everything else.
* **Config C (one kink):** config A plus TS × 1[TS < 0]. Zero is the natural break of the curve, not a fitted number.

## 5. Standard errors and small-sample problems
* h = 1: Newey-West, lags fixed at 7 (= 4(T/100)^(2/9), T ≈ 1,800).
* h = 5: Newey-West lags 10 (2h), plus Hodrick (1992) standard errors, plus five non-overlapping subsamples (one per weekday start). All five must have the same sign.
* TS and LV are persistent (ρ ≈ 0.98), so the Stambaugh bias needs a moving-block bootstrap (block 20 days, 5,000 draws) for every p-value.
* Tails: report each slope without 5-6 Feb 2018 and without Mar 2020. A sign that flips when one week is dropped is not a finding.

## 6. Economic sense (sign restrictions, one-sided tests)
| | TS | VRP | TR | LV |
|---|---|---|---|---|
| SVXY | + | + | + | free |
| VIXM | − | − | − | free |
| GLD | 0 | 0 | 0 | free (RY −) |
Cross-equation: b(VIXM) and b(SVXY) of opposite sign on TS and VRP (Wald). Gold has no carry link to VIX: our prior is zero, and its job is diversification. If gold's slopes come out «significant» in discovery, treat that as a warning of snooping, not as support.
**Key kill test:** re-run with r/σ̂ as the dependent (σ̂ = HAR + VIX forecast, F1). If TS/VRP lose significance, the light is only «hold less SVXY when vol is high». That is sizing (H32/H33), not return predictability.

## 7. Significance, OOS, multiple testing
* Discovery: Holm across 3 assets × 2 horizons × 3 state slopes = 18 one-sided tests, family-wise 5 %; plus a joint Wald per equation.
* OOS R² (Campbell-Thompson) = 1 − Σ(r − r̂)² / Σ(r − r̄)², with r̄ the expanding historical mean. Coefficients are re-estimated monthly on an expanding window (pseudo-OOS 2014-2018 inside discovery). Confirmation is scored with coefficients frozen at end-2018 and also with expanding re-estimation. Clark-West test for nested models; BH q 0.10 across the 6 asset × horizon cells.
* Worth trading: daily OOS R² ≥ 0.10 % and 5-day ≥ 0.5 % (≈ +0.25 Sharpe a year by Campbell-Thompson); green-amber gap in SVXY's 5-day mean ≥ 0.3 % (over two round trips). These hurdles are guesses, fixed now.
* Registry: one id, configs A-C = 3 trials toward the DSR.

## 8. From output to the light (nothing fitted on the full sample)
Every month, using data to that date only: μ̂(i,t) = x_t'B̂ (expanding), σ̂(i,t) = HAR + VIX for SVXY and VIXM, 63-day vol for GLD. Hold argmax_i μ̂/σ̂ if it beats the hurdle (round-trip cost / h), else cash. **Green** = SVXY, **amber** = GLD, **red** = VIXM. The states come from the coefficients, so there is no cut to tune. Fixed 10 % volatility target, no leverage, same for the benchmark.
Gate benchmark: the same vol-targeted SVXY with the VIX/VIX3M exit (H33) at equal exposure. A light that does not beat it adds nothing.
**Kill before the gate:** a state slope signed against §6 in confirmation, OOS R² ≤ 0 on SVXY at both horizons, or the skipped-day diagnostic holding all the effect.
