# Edge board · 18 · Statistician and red team (24 Dec 2026)

Lens: is the brief's "valid" the right test, and what has the best chance of passing it honestly. No data was
looked at for this note. Numbers marked (guess) are priors, not results. Not investment advice.

## 1. The definition, attacked

**Power (first principles of sampling).** For a rank IC, the standard error is about 1/sqrt(n_eff). The smallest
true IC we can detect with 80 % power at one-sided 5 % is about 2.49/sqrt(n_eff):

| Horizon (weekly sampling) | n_eff discovery (~1,000 wk) | min IC | n_eff confirmation (~400 wk) | min IC |
|---|---|---|---|---|
| 1 week | 1,000 | 0.08 | 400 | 0.12 |
| 4 weeks, overlapping | ~250 | 0.16 | ~100 | 0.25 |
| 13 weeks, overlapping | ~77 | 0.28 | ~31 | **0.45** |

Return predictors in the literature have weekly ICs of 0.02-0.08. So for **return** targets the definition can
barely be passed even when the effect is real: a true IC of 0.05 at 1 week shows up in confirmation only about
1 time in 4. At 13 weeks only huge effects can pass. Risk targets (volatility, correlation) have ICs of 0.3-0.7,
so they pass easily. This means the definition **favours risk targets by construction**. That is fine, but "valid"
will then mostly mean "persistent risk", not "edge".

**Overlapping horizons.** Weekly samples of 13-week forward returns give 13 times fewer independent points than
they seem to. Rule: use non-overlapping samples, or HAC (Newey-West, lag h-1) or Hodrick standard errors, and a block
bootstrap with blocks of at least h. With a persistent X (dollar 13w, VIX level, MVRV) in-sample slopes are also
biased (the Stambaugh bias); the out-of-sample requirement limits this, but it does not remove it.

**Where it is too loose.**
* *"Naive benchmark" is not named.* Constant variance is beaten by any vol-clustering model, and that proves
  nothing. The benchmark has to be **what a careful practitioner already uses**: HAR + VIX for volatility,
  expanding mean for correlation, expanding mean return (not zero) for returns.
* *Same sign is weak.* With 31 effective points, the sign comes out the same by chance 50 % of the time. Ask for
  out-of-sample skill in each half with DM p ≤ 0.10, not just the same sign.
* *One episode can carry it.* Discovery contains 2008 and confirmation contains 2020 and 2022. Add this: the skill must
  survive with the worst 13 weeks of each half removed.
* *Mechanism is a story.* It is unfalsifiable as written (narrative fallacy). It should name an observable
  implication that is tested too.
* *No economic size.* A relationship can be valid and still useless (the "true but not tradable" trap, H4 and H21).

**Where it is too strict.** Only the 13-week horizon problem. Either drop horizons longer than 4 weeks or score
them on 2027+ forward data.

**The BH family and contamination (Bayesian update).** The scan computed discovery **and** confirmation statistics
for all 1,783 cells. Every cell in that grid has therefore had its confirmation window seen, so the confirmation
window is no longer a blind test for any of them. Dollar 13w → BTC 13w is the clearest case. It was picked as the
best of 1,783 on both windows, so its confirmation IC of −0.38 is part of the selection and does not confirm
anything. It also sits at 13 weeks, where n_eff is about 31 (and BTC before 2015 was a different asset). Verdict:
**dollar → BTC can only be validated on data from 2027 on** (H28's forward check). It must not enter this BH family
as if it were fresh. Rules:
1. The family is every candidate the board submits across all lenses (likely 12-20). Under BH at m = 15 the best
   p must be ≤ 0.0067, so weak candidates only cost power.
2. A candidate whose (X, Y, h) or a near neighbour is in the scan grid does not count as confirmed on 2019-2026.
3. 2019-2026 has also been looked at by all 221 trials. The only fully blind sample is the future. So every pass here
   goes to the signal register before it is called valid.

**What 23 rejections tell us.** They are evidence against public slow return signals (likelihood ratio high),
not against the gate: H23, H4 and H27 show the pipeline does find true risk effects. What is missing is a
**positive control**, a test that must pass if the gate and data are sound. Candidate A is that control.

## 2. Candidates

**Useful versus true.** A relationship is useful if it changes a decision (size, hedge, exposure) and the
improvement survives costs against what you would do anyway. A risk forecast does not need to beat the market's
price to be useful for **sizing** a long book. It does need to beat implied vol to be useful for **trading**
volatility, and we know it does not (H23, H27). So judge risk candidates on drawdown and expected shortfall at
equal average exposure, not on Sharpe. Vol-managed alpha out of sample is disputed in the literature.

**A · Positive control: VIX → next-week SPY variance (boring, almost certainly true).**
X = VIXCLS close on Friday t, squared and scaled to a weekly variance, added to HAR terms (SPY realised variance over the
last 1, 5 and 22 days, from daily log closes). Y = sum of squared SPY daily log returns over the next 5 trading
days. Weekly, 1993-2018 discovery, 2019-2026 confirmation, re-estimated every week on an expanding window. Skill is
the QLIKE loss. Benchmark: HAR alone. Sign: positive weight on VIX. Mechanism: implied vol includes information that options
traders pay for. The VRP inflates the level but not the ranking. Prior that it is valid: **0.93** (guess). It is not a
discovery (H23 already uses it). Kill: if it fails, stop, because the pipeline is broken.

**B · Stock-bond correlation persists (useful for hedging).**
X = correlation of SPY and IEF daily returns over the last 126 trading days at the end of week t. Y = their
correlation over the next 20 trading days, sampled every 4 weeks without overlap (about 210 / 95 points). Sample 2002+.
Skill is MSE, DM test. Benchmark: the expanding mean of 20-day correlations. Sign: positive slope. Mechanism: the
correlation follows the inflation-versus-growth regime, which is slow (Campbell-Sunderam-Viceira). So a 60/40 book
that assumes a constant hedge carries hidden risk. It is risk, not a payer. Prior: **0.80** (guess). The main risk is
the 2021-22 flip landing in confirmation. Kill: MSE reduction ≤ 0 in either half, or DM p > 0.10.

**C · Scheduled releases raise 2-year yield variance (event time).**
X = 1 if CPI or payrolls is released that day (ALFRED release dates, known weeks ahead). Y = (ΔDGS2)² that day.
Model: trailing 60-day mean of (ΔDGS2)² times a multiplier for release days, estimated on an expanding window. Daily, 1999-2018
discovery (~480 release days), 2019-2026 confirmation (~190). Skill is QLIKE. Benchmark: the trailing mean without the
dummy. Sign: release days have higher variance. Mechanism: scheduled information arrival (H3 found release-day moves
follow the surprise). Useful for sizing rates exposure around releases. Prior: **0.85** (guess). Kill: QLIKE gain ≤ 0
in either half.

**My one bet: B.** A is the control and C is near certain but narrow. B has the best combination of prior and usefulness. If B passes,
the strategy step is a fixed rule that sizes the bond sleeve down when the forecast correlation is above 0, judged on
drawdown at equal exposure.
