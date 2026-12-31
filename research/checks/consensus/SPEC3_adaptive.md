# Round 3: models that adapt (written 26 Dec 2026, before any result)

Rounds 1 and 2 used fixed models (OLS on all past data). The bottom-up core CPI model beat the consensus in the calm
2012-17 years and lost in the 2021-23 shock, when the surveyed economists changed their view faster. Round 3 asks
whether models whose coefficients drift and whose weights move between candidate models, falling back to the
consensus when nothing works, can beat the consensus across regimes.

## Theory and code it follows
- Dynamic Model Averaging (Raftery, Kárný and Ettler 2010; Koop and Korobilis 2012, *Forecasting inflation using
  dynamic model averaging*, IER). Each candidate model is a time-varying-parameter regression run by a Kalman filter
  with a forgetting factor; the model weights are updated by each model's predictive likelihood, also with forgetting.
- Implementation follows the eDMA R package (Catania and Nonejad 2018, JSS, CRAN/GitHub `eDMA`): state forgetting δ
  averaged over the grid {0.90, 0.95, 0.99} (package default), model forgetting α = 0.99 (package default), observation
  variance forgetting β = 0.96 (their inflation example), prior θ0 ~ N(0, g·S0·I) with g = 100 (package default),
  Student-t predictive density (West and Harrison discount DLM with unknown variance, as in Dangl and Halling 2012).
  Written here in numpy and checked against recursive OLS (δ = β = α = 1 must give the same forecasts) and on a
  synthetic break before it touches the release data.
- Why it should help (Rossi 2013, *Advances in forecasting under instability*; Pesaran and Timmermann 2007): with
  breaks, full-sample OLS keeps old coefficients for years; discounting old data trades a little variance for much
  less bias. Why it may not: the consensus is the median of ~70 economists who already adapt with private information.

## Target, models and candidates (fixed now, no change after the run)
For each of the 8 round-1 releases the target is the surprise s = first print − ForexFactory consensus; the forecast is
consensus + predicted surprise. Candidates are the round-1 regressors (`SPEC.md`, `surprise.py` `rows_for`), all 2^k
subsets, each with a time-varying intercept, times the 3 values of δ. The intercept-only model with a small intercept is
the consensus itself, so when nothing works the average falls back to it.

Core CPI adds one candidate: the gap between an **adaptive bottom-up forecast** and the consensus. The adaptive
bottom-up uses the 14 components, drivers and 60-month aggregation of `SPEC2_core_bottomup.md`, with each component's
OLS replaced by the same DMA (its SPEC2 regressors as candidates, all subsets with a drifting intercept).

Regressors are standardised with their mean and standard deviation over each series' first 36 observations (point in
time). The observation variance starts at the variance of the target over the same 36 observations. Pandemic months
(Mar 2020-Jun 2021) are skipped: no forecast, no update.

## Scoring
First print against the consensus, RMSE, Diebold-Mariano (Newey-West, lag 4 for weekly claims), Bonferroni × 8.
- Development: 2012-17 and 2018-Mar 2023. Already seen with fixed models in rounds 1-2 (disclosed).
- Confirmation: releases from Apr 2023 to Mar 2025 (second public FF file). Untouched for 7 releases; for core CPI
  it was looked at once in trial 2b, so core CPI has no clean confirmation here: its clean test is the live record
  from January 2027.

Pass (candidate for the live record): lower RMSE than the consensus in both development halves and in confirmation,
and a pooled development DM one-sided p < 0.05 after Bonferroni × 8. The DMA weights fall back to the consensus, so a
skill near zero is the expected null; three coin flips alone would pass one release in eight about 65 % of the time,
which is why the pooled p is required too. Diagnostics reported, not scored: the weight on the intercept-only models
over time (does the model switch itself off in the shock?), the average δ, the inclusion probabilities, and the
adaptive bottom-up alone against the consensus.

Prior before running (guess): 10 % that any release passes. A fail closes adaptive surprise models on these
regressors; it says nothing about edges smaller than about 5 % RMSE, which these samples cannot detect.
