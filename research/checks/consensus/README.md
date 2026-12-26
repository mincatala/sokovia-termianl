# Beating the consensus on US releases (26 Dec 2026)

Spec fixed before the run: `SPEC.md`. Data: `build.py` (ForexFactory consensus and first prints, Jan 2007 to Feb 2023,
from the public GPL-3 dataset github.com/epsoft/dataset-forexfactory, kept in `research-hist/ff_consensus.parquet`, not in
the repo; TOTALSA from FRED). Scored on the first print, out of sample 2012-2017 and 2018-Feb 2023, pandemic months out.

## 1. The engine's current models vs the consensus (`baseline.py`)
RMSE ratio engine / consensus (below 1 = engine better). Revised inputs flatter the engine, so a loss is conclusive.

| Release | 2012-17 | 2018-23 |
|---|---|---|
| CPI m/m | 1.56 (p 0.001) | 1.51 (p 0.001) |
| Core CPI m/m | **0.92** (p 0.11) | 1.16 |
| Core PCE m/m | 1.06 | 1.37 (p 0.004) |
| Payrolls | 1.16 | 1.17 |
| Unemployment rate | 1.06 | 1.06 |
| Retail sales | 1.16 | 1.50 |
| Core retail sales | 1.07 | 1.08 |

## 2. Consensus + predicted surprise (`surprise.py`)
Surprise regressed on gasoline, ADP surprise, survey-week claims, vehicle sales, CPI/PPI surprises, anchoring
(consensus − previous print) and the previous surprise. RMSE skill vs consensus (above 0 = better), DM p:

| Release | 2012-17 | 2018-23 |
|---|---|---|
| CPI m/m | +0.2 % | −3.5 % |
| Core CPI m/m | +6.5 % (p 0.044, 0.35 after ×8) | −7.7 % |
| Core PCE m/m | +2.3 % | +1.3 % (MAE worse in both) |
| Payrolls | −2.0 % | −13.5 % |
| Unemployment rate | +0.1 % | −2.1 % |
| Retail sales | −4.3 % | +2.5 % |
| Core retail sales | −0.5 % | +4.1 % |
| Initial claims (weekly) | −0.9 % | +1.6 % |

None beats the consensus in both halves; no p-value survives the ×8 adjustment. Full-sample coefficients say why:
the consensus already prices gasoline (CPI coefficient 0.004 per 1 % gas move), the ADP surprise (−0.06) and claims.

Reading: with public inputs the consensus is the best forecast of the first print; a model can only add value with
information the surveyed economists do not have, or by combining with them. Not investment advice.

## 3. Round 2: core CPI from the bottom up (`bottomup.py`, spec `SPEC2_core_bottomup.md`)
14 components, each with its own driver (Manheim used-vehicle index for used and new cars, jet fuel for airfares, the
6-month rent panel for OER and rent, used-car prices six months before for transportation services), weights estimated
from the previous 60 months. Scored against the consensus on the first print.

| | 2012-17 | 2018-Feb 2023 | Apr 2023-Mar 2025 (trial 2b, one look) |
|---|---|---|---|
| Bottom-up RMSE vs consensus | 0.079 vs 0.086 (sign right 76 %) | 0.134 vs 0.115 | 0.082 vs 0.076 (sign 8 of 14) |
| Consensus + b × (bottom-up − consensus) | 0.080 (DM p 0.003) | 0.120 | 0.076 vs 0.076 (p 0.93) |

It beat the consensus in the calm years and lost in the 2021-23 shock; the registered follow-up on untouched 2023-25
data failed too, so core CPI bottom-up is closed. The surveyed economists use the same inputs (Manheim, jet fuel, the
rent panel) and adapt faster when the regime changes.

## 4. Round 3: models that adapt (`adaptive.py`, `dma.py`, spec `SPEC3_adaptive.md`)
Dynamic Model Averaging (Koop and Korobilis 2012; eDMA defaults: δ over {0.90, 0.95, 0.99}, α 0.99, β 0.96, g 100):
every subset of the round-1 regressors as a time-varying regression, weights moved by recent predictive accuracy, the
intercept-only model (= the consensus) as the fall-back. Core CPI adds the gap to an adaptive bottom-up forecast (each of
the 14 components by DMA). `python3 dma.py` checks the filter: recursive OLS in the limit (gap 7e-10), tracks a
synthetic break (RMSE 0.32 vs OLS 1.34), keeps noise out.

| Skill vs consensus (1 − RMSE ratio) | 2012-17 | 2018-Mar 2023 | Apr 2023-Mar 2025 |
|---|---|---|---|
| Headline CPI | +2.2 % | −3.1 % | −2.8 % |
| Core CPI (confirmation seen once before) | +6.6 % (p 0.011, 0.09 after ×8) | −11.1 % | +2.9 % |
| Core PCE | +0.6 % | −1.3 % | −3.0 % |
| Payrolls | −2.6 % | −11.7 % | +2.8 % |
| Unemployment rate | +3.7 % | +1.1 % | −4.0 % |
| Retail sales | −1.3 % | −3.0 % | −10.6 % |
| Retail ex autos | +1.7 % | −1.8 % | −11.4 % |
| Weekly claims | −1.1 % | +0.8 % | +1.7 % |

Nothing passes. The weights show why: for core CPI the weight on the consensus fell to 2-4 % in 2019-21, so the model
trusted the bottom-up gap right into the shock and only moved back (11 %) in 2022. With the literature's forgetting
(α 0.99 ≈ 100 months of memory) a monthly model adapts in years; the surveyed economists adapt in weeks. Adaptive
bottom-up alone: 0.077 vs 0.086 (2012-17), 0.139 vs 0.115 (2018-Mar 2023), 0.077 vs 0.076 (2023-25).
