# H48 (discovery only, not registered): ECMWF forecast as the weather makers' model (25 Dec 2026)

Question: H47 showed that resting bids on cheap temperature buckets lose without a model. The best weather wallets
look like forecast-model makers. Does a free forecast, calibrated point in time, pick the good fills?

Data
- ECMWF IFS HRES open data, 00z and 12z runs, 25 Jan-15 Dec 2026 (650 runs), mx2t3 / mn2t3 at steps 9-84 h,
  bilinear at the 53 resolution stations (`backfill.ecmwf_points`, Google Cloud mirror `ecmwf-open-data`; the AWS
  bucket throttles with 503). Known at run + 8 h. Daily max/min = max/min of the 3-hour windows whose midpoint is in
  the local day.
- The H47 sample (2,000 events, 21,893 markets, 3.1 M taker trades). Realised value = the winning bucket.
- Calibration point in time: bias and spread per city × kind from events already finished, shrunk to the unit
  average (k = 10). Probability of a bucket = Normal(HRES + bias, sigma) over the bucket ± 0.5.

Results
- HRES under-forecasts: realised − HRES = +0.8 °C (+1.2 °F), sd 1.5 °C / 2.8 °F; per city × kind sd ~1.3.
- At 236,000 decision snapshots (every 3 h, 48-12 h before the day ends), the price beats the model:
  Brier 0.0602 vs 0.0703 (Feb-Jul) and 0.0566 vs 0.0718 (Aug-Dec). Blend logit: the model gap carries 0.11
  (SE 0.03) beyond the price. The model adds a little, and the market already holds most of what it knows.
- H47 fills (band 0.03-0.60) kept only when model probability − bid ≥ m:

| delta | m | Fills | Net c | Feb-Jul c | Aug-Dec c |
|---|---|---|---|---|---|
| 0.01 | none | 8,860 | −2.37 | −1.39 | −3.26 |
| 0.01 | 0.10 | 1,193 | −1.25 | −0.63 | −1.70 |
| 0.03 | none | 7,846 | −1.80 | −0.89 | −2.62 |
| 0.03 | 0.05 | 1,991 | −0.83 | −1.16 | −0.54 |
| 0.03 | 0.10 | 1,149 | −0.49 | −1.45 | +0.24 |
| 0.03 | 0.15 | 559 | +1.12 | +0.47 | +1.55 |

  The filter helps, but only the last of 12 cells is positive. There the model says 28 % and the buckets win 8.6 %:
  where the model disagrees most with the price, the price is right.

Decision: stopped at discovery. The one positive cell was picked after the fact, and it would be worth about
$1-2 k a year at the books' depth even if it were real. The winners have something better than one deterministic
model: ensembles, several models, quotes updated within minutes of each run, both sides of the book.
