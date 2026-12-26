# Beating the consensus on US releases: specification (written 26 Dec 2026, before any result)

Goal: a forecast for each high-impact US release that is more accurate than the consensus, so the engine's
Sokovia forecast (`buildForecasts`) can be graded against consensus, not only against a naive model.

## Data
- Consensus, first print and previous (revised) value as shown on ForexFactory, Jan 2007 to Mar 2023:
  public dataset github.com/epsoft/dataset-forexfactory (GPL-3, `events.csv`). Kept in the project's research folder
  (`research-hist/ff_consensus.parquet`), not in the repo. The `actual` is the value released that day (first print).
- Confirmation sample, never used to design or tune: Apr 2023 onwards (a second public FF dataset to Apr 2025, if the
  host is allowed) and the engine's own `fclog.json` from Dec 2026.
- Inputs known before each release: retail gasoline (GASREGW, weekly), light vehicle sales (TOTALSA, out on the 1st-3rd
  business day of the next month), initial and continuing claims for the payroll survey week (week ending on the
  12th-18th; continuing claims for it are out about 12 days later, before payrolls), the ADP print and its consensus
  (from the same FF file, out two days before payrolls), and the same month's CPI and PPI prints and consensus
  for core PCE.

## Model (one per release, fixed now)
Forecast = consensus + predicted surprise, with surprise = first print − consensus, estimated by OLS on an expanding
window (first 60 months training, so the out-of-sample run starts in 2012). Pandemic months Mar 2020 to Jun 2021 are left
out of estimation and scoring, as in the engine (`FC_SKIP`).

| Release | Regressors of the surprise (all known before the release) | Source of the idea |
|---|---|---|
| CPI m/m | gasoline m/m (monthly average), consensus − previous print, previous surprise | Knotek-Zaman (gasoline); Campbell-Sharpe 2009 (anchoring) |
| Core CPI m/m | consensus − average of last 3 prints, previous surprise, January dummy | anchoring; residual seasonality |
| Core PCE m/m | same month's core CPI surprise, same month's core PPI surprise, previous surprise | CPI/PPI → PCE translation |
| Non-farm payrolls | ADP surprise, survey-week change in initial claims, consensus − previous print, previous surprise | Cajner et al.; anchoring |
| Unemployment rate | survey-week % change in continuing claims, last change in the rate, consensus − previous print | flows; sampling-noise reversal |
| Retail sales m/m | vehicle sales m/m, gasoline m/m, consensus − previous print, previous surprise | autos and gas stations are ~28 % of sales |
| Core retail sales m/m | gasoline m/m, consensus − previous print, previous surprise | gas stations are in the core |
| Initial claims (weekly) | consensus − previous print, previous surprise | anchoring |

## Scoring
- Benchmark: the consensus itself (predicted surprise 0).
- Out-of-sample RMSE and MAE of Sokovia vs consensus; Diebold-Mariano on squared errors (Newey-West, lag 0 for monthly,
  4 for weekly); sign hit rate of the predicted surprise when it is larger than half the release's rounding step.
- Halves: 2012-2017 and 2018-Mar 2023. A release counts only if Sokovia beats the consensus in both halves.
- Grade as in the terminal (`fcGrade`): p-values Bonferroni-adjusted for the 8 releases (trials = 8).
- No regressor is added or removed after this run. A later change is a new trial, tested only on the confirmation sample.
