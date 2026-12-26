# Round 2: core CPI from the bottom up, with alternative data (written 26 Dec 2026, before any result)

Round 1 (`SPEC.md`) found that no model on public headline inputs beats the consensus. Round 2 does what sell-side
economists do by hand: forecast each part of core CPI with its own driver, then add the parts up.

## Target and benchmark
Core CPI m/m, first print (ForexFactory `actual`), against the ForexFactory consensus.
Development: out of sample 2012-2017 and 2018-Feb 2023 (pandemic months Mar 2020-Jun 2021 out, as before).
Confirmation, looked at once and only if development passes: releases from Apr 2023 to Mar 2025 (second public FF file).

## Components and drivers (fixed now)
All CPI series are BLS seasonally adjusted m/m (FRED `CUSR0000…`, today's vintage). Each component model is an OLS
re-estimated at every release on earlier months only.

| Component | FRED id | Regressors (all known before the release) |
|---|---|---|
| Owners' equivalent rent | SEHC | own m/m at lags 1, 2, 3 and 6 (the 6-month rent panel echoes) |
| Rent of primary residence | SEHA | own m/m at lags 1, 2, 3 and 6 |
| Lodging away from home | SEHB | own 12-month average |
| Used cars and trucks | SETA02 | Manheim used vehicle index SA m/m for the same month and the two before (Cox Automotive), own lag 1 |
| New vehicles | SETA01 | own 3-month average, Manheim m/m two months before |
| Airline fares | SETG01 | jet fuel m/m (Gulf Coast, monthly average) same month and one before, own lag 1 |
| Transportation services (holds motor vehicle insurance and maintenance) | SAS4 | own 3-month average, 12-month change of used-car CPI six months before (the insurance channel) |
| Medical care services | SAM2 | own 3- and 12-month averages |
| Medical care commodities | SAM1 | own 12-month average |
| Apparel | CPIAPPSL | own 12-month average |
| Household furnishings and operations | SAH3 | own 12-month average |
| Recreation | CPIRECSL | own 12-month average |
| Education and communication | CPIEDUSL | own 12-month average |
| Other goods and services | CPIOGSSL | own 12-month average |

Aggregation: the weights are estimated, not typed in. At each release, core m/m is regressed (OLS, no intercept) on the
14 components' actual m/m over the previous 60 months; those weights are applied to the 14 forecasts.

## Two forecasts, scored against the consensus
1. **Bottom-up**: the aggregated forecast itself.
2. **Combination**: consensus + b × (bottom-up − consensus), b estimated by OLS on earlier releases (one number).

Pass: lower RMSE than the consensus in both halves of the development period, then in the confirmation period.
Diebold-Mariano p reported with a ×2 adjustment (two forecasts). No component, lag or driver changes after the run.

Change made before any result: motor vehicle insurance (SETE) and maintenance (SETD) are not on FRED and the BLS API had hit its daily limit, so both are replaced by transportation services (SAS4), which contains them; apparel, recreation, education and other goods use their FRED names. Airline fares stay as their own component; the weight regression handles the overlap.

## Development result and one registered follow-up (written after the development run, before any look at Apr 2023 onwards)
Development failed the pass rule: the bottom-up forecast beat the consensus in 2012-17 (RMSE 0.079 vs 0.086, sign of the
surprise right 76 % of 72 releases; combination DM p 0.003) and lost in 2018-Feb 2023 (0.134 vs 0.115), the inflation shock.
So the original confirmation step does not run.

Follow-up trial 2b, registered here before looking: "outside an inflation shock the bottom-up forecast is better than the
consensus". Tested once on the untouched releases Apr 2023-Mar 2025 (24 core CPI prints), same code, nothing re-tuned.
Pass: lower RMSE than the consensus and the sign of (forecast − consensus) right more than half the time on prints that
differ from the consensus, with the binomial p reported. Low power (24 releases): a pass is a candidate for the live record,
not a proven edge; a fail closes core CPI bottom-up.
