# Edge board · 1 · Statistician & research-process designer

Not investment advice. Numbers below come from `research/registry/trials.ndjson`, `research/findings/*.json` and the
formulas in `research/sokoresearch/stats.py` (DSR with sr0 = σ_trials·E[max of N], one-sided 5 %).

## Thesis
The gate did not fail us; the **unit of test** did. With 2-14 years of out-of-sample (OOS) data, a stand-alone timing
Sharpe can only be confirmed if it is ≥ 0.8-2.5, and nothing public and slow is that good. Spend the next round on
claims with **many independent observations** (loss differentials: volatility, cost, calibration), not on more Sharpe hunts.

## What the gate can detect (power table)
"Years" means OOS years after walk-forward and holdout, not history: H19 has 3.5 y of data but **1.57 y OOS**, H2 has 9.3 y and H7 13.7 y.
The figures are the true annual Sharpe at which DSR ≥ 0.95 is reached with 50 % / 80 % power, at the minimum trial variance
(more varied configurations make it worse).

| OOS years | N=1 config | N=8 | N=18 | BH alone, m=24, 80 % |
|---|---|---|---|---|
| 1.5 (H19) | 1.34 / 2.03 | 2.53 / 3.22 | 2.86 / 3.54 | 2.84 |
| 3.5 | 0.88 / 1.33 | 1.66 / 2.11 | 1.87 / 2.32 | 1.86 |
| 5 | 0.74 / 1.11 | 1.39 / 1.76 | 1.56 / 1.94 | 1.56 |
| 9 (H2) | 0.55 / 0.83 | 1.03 / 1.31 | 1.17 / 1.45 | 1.16 |
| 14 (H7) | 0.44 / 0.66 | 0.83 / 1.05 | 0.94 / 1.16 | 0.93 |

Observed vs. the bar each one needed (50 % power): H7 0.37 vs 0.83 · H2 0.55 vs 1.03 · H19 0.45 vs ~2.5. All three are **consistent
with zero**, and their DSRs (0.47 / 0.36 / 0.23) say so. The gate is **correctly strict**: with this much data it could not tell
these apart from luck at any honest threshold. Making it looser would add false positives, not edge. The other filters are mild:
P(holdout > 0) is 0.69 for a true Sharpe of 0.5, and P(≥ 2 of 3 subperiods > 0) is 0.86-0.93 for these three.

Three process defects the board should know about (reported only, nothing changed):
1. **DSR is deflated per hypothesis, not over all 221 trials** (`gate.evaluate`: `prev` filters by `hid`). The "221 budget" in the
   recap is not what binds. What binds across hypotheses is BH over m (m=24 needs p ≤ 0.0042, i.e. t ≈ 2.64). Splitting off a variant
   as a new id (H21 → H21b) therefore resets the DSR. That is a loophole.
2. **A robust idea fails PBO by construction.** If every configuration has the same true edge, the OOS ranking is random and PBO ≈ 0.5
   (H7 0.52, H2 0.53, H18 0.64). A single pre-registered configuration returns PBO = NaN, and `not (nan <= 0.30)` rejects it. The
   most honest design (N=1) cannot pass.
3. **H5's void trials poison its variance.** The buggy run's per-period SRs (up to 0.27) set sr0 = 0.216 per period (≈ 3.4 annual),
   so H5's DSR stays 0 for good. Void trials should count in N but not in σ_trials.
Changing any of these is the owner's call, outside this board.

## How to spend the trial budget
* Cost per hypothesis: E[max] grows 1.30 → 1.46 → 1.85 → 2.28 for N = 6 / 8 / 18 / 50. Each doubling of the configuration sweep adds about 0.4σ to the bar.
* Cost across hypotheses: the BH bar grows slowly (t 2.64 at m = 24, 2.81 at m = 40).
* **Recommendation: few deep bets.** Allow at most 4 new hypothesis ids per quarter. Each one gets ≤ 4 configurations fixed for economic
  reasons, written in the TOML before any data is touched. Variants of an earlier idea get that idea's id, so they share its trials.
* **Near misses on fresh data are not a viable path.** Years of live register needed for one-sided 5 % at the observed Sharpe
  (50 % / 80 % power): H7 19.8 / 45 y, H2 8.9 / 20 y, H19 13.4 / 30 y. With the usual 50 % haircut for selection: 36-180 y.
  Freeze them in the register as **kill switches** (stop if the running t < −1 after 2 y), never as confirmations.
* Combining the weak signals (H2 + H7 + H18 + H19) does not rescue them either. The components were picked after seeing the
  results, so honest N ≈ 40 and E[max] ≈ 2.2. Even an optimistic combined Sharpe of 0.8 over 9 y needs about 1.28.

## Top 2 directions (with kill criteria)

**D1 · Change the unit of edge to loss differentials with large N.** We already hold *true but untradable* findings with
huge t-statistics: GEX vs same-day range (rank corr −0.52; −0.26 net of yesterday's range) and the liquidation imbalance at 1 h
(IC −0.05, t −12 to −17). A volatility or range forecast is scored with a Diebold-Mariano test on QLIKE against a HAR / yesterday-range
baseline over thousands of days, so power comes in months, not decades. It turns into money through **risk reduction**: vol targeting,
smaller drawdowns, sizing the existing long-only exposure.
*Kill if:* DM p > 0.01 out of sample over ≥ 500 days, or the QLIKE gain is < 5 %, or the vol-targeted book shows no lower drawdown or
tracking error net of costs over 2008-now. The conversion to money is written down before testing.

**D2 · A cost-reduction track on the live recorder.** Paired tests are cheap. To detect a 2 bp saving per trade with an 10 bp
standard deviation at 80 % power takes about **155 paired fills**. Test whether the H21 / H4 signals choose *when* to execute an
already-decided rebalance better than a naive TWAP, compared on the same orders. This keeps the "signal exists but < 14 bp round
trip" finding useful without asking it to pay for a whole trade.
*Kill if:* after 200 paired simulated fills the mean saving is < 1 bp or its 95 % CI includes 0, or the recorder has < 90 % uptime
(gaps make the sample unrepresentative).

## Biggest risk of my own proposal
**Detectable but worthless.** A better volatility forecast or 2 bp saved on execution may be statistically certain and still
economically tiny for a small book. The board could also read "change the unit" as moving the goalposts. Mitigation: the money
conversion and the minimum useful effect go into the pre-registration, so a significant but tiny result counts as a rejection.
D2 also depends on the PC engine staying up, and the recorder only holds days of data so far.

## What the board should STOP doing
1. Daily or monthly **timing tests on < 5 y of crypto**. The gate cannot see anything below Sharpe ~1.5-2.5 there.
2. **Parameter sweeps** and new ids for variants (H21b): they cost DSR and dodge it.
3. **Leaking holdouts**: H10-H17's notes show whole-sample tables, which spent their holdouts. Notes may show the research window only.
4. Calling near misses "evidence". Observed 0.37 at N = 8 is what noise looks like.
5. Treating the 221 count as the budget. The binding constraints are N per idea and m across ideas.
