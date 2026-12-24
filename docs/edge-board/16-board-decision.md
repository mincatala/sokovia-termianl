# Edge board · 16 · Two decisions (24 Dec 2026)

Thinking only, no data touched, no trial spent. Not investment advice.

## Decision 1 · CTA models: DBMF passed (0.54 / 0.62), CFTC failed (0.08)
* **Statistician: (b).** The 0.3 threshold was fixed before the run. Relaxing it after seeing 0.08 is a forking path, and the 0.70 beta check added afterwards counts for nothing.
* **Microstructure: (c).** The basis-trade explanation is credible (leveraged-fund net short in ES is mostly cash-futures arbitrage), so the check was badly chosen. Write a better one now and use it only on data from 2027 on.
* **Macro: (a).** DBMF is the economically relevant proxy and 0.62 is a decent fit.
* **Red team: (b).** DBMF is itself a trend replicator. Tracking it shows our model is a trend model, not that it measures flows. "4 of 12 stops" is our construction, not BofA's data.
* **Majority: (b), plus (c) for the future.** The CTA model is not used as a flow proxy in any test, so **F3 and F4 are dropped.** The terminal display (Nomura) may stay, labelled "tracks DBMF 0.54; not validated as a flow measure". A new forward check is fixed now: weekly correlation of model equity weight vs DBMF 63-day equity beta ≥ 0.5 on 2027+ data only. F1 (vol control) and F2 (roll-off) do not use the CTA model, so the rule does not cover them. They stay parked as trades.

## Decision 2 · The one test today: the combined vol forecast (forecast test, no trading trial)
It is the only candidate that survives Decision 1, builds on the one fact the gate confirmed (H4: GEX predicts range), and spends no trading trial. Prior that it passes: 25 % (a guess).

**Spec (fixed now, one config, no variants):**
* **Target:** y(t) = log RV5(t), where RV5(t) = Σ r²(t+1…t+5) and r = log close-to-close return of SPY adjusted close. Forecast made at close t.
* **Baseline (HAR + VIX):** y on a constant, log RVd = log r²(t), log RVw = log mean r²(t−4…t), log RVm = log mean r²(t−21…t), and log VIXCLS²(t). Each daily r² is floored at 1e-6.
* **Full model = baseline + 3 terms:**
  1. **GEX z(t):** GEX standardised by its expanding mean and std up to t. Residualising on VIX changes nothing in a regression that already holds log VIX², so it is skipped and reported only as a reading.
  2. **OpEx share(t):** share of the 5 target sessions that fall in the 5 sessions after monthly OpEx (third Friday, or Thursday on holidays).
  3. **Fragility B(t):** over the yahoo_daily ETFs with data at t (excluding SPY), the share with |r| > 3 × their own 21-day std (t−21…t−1), averaged over t−4…t.
* **Estimation:** expanding OLS. Fit first at end-Dec 2012 on all rows since inputs exist (mid-2011), then refit at every month-end. Only rows whose target is fully realised by the refit date are used (drop the last 5). Variance forecast F = exp(ŷ + s²/2), with s² taken from the training residuals, for both models.
* **Loss:** QLIKE, L = RV5/F − log(RV5/F) − 1. Gain = 1 − mean L(full) / mean L(base).
* **Samples:** OOS 2016-01 → latest (report) and **2018-01 → latest (decides)**. GEX before 2017 is a vendor backcast.
* **Pass rule:** in 2018+, gain ≥ 3 % **and** one-sided Diebold-Mariano p < 0.05 (Newey-West lag 5, Harvey-Leybourne-Newbold correction), **and** gain > 0 in both 2018-21 and 2022+. Single-term ablations are reported, never used to pass.
* **Timing:** GEX and VIX for day t are known in the evening of t, before r(t+1). Run `test_lookahead.py` first.
* **Registry:** booked as 1 forecast trial.

**If it passes:** the forecast goes to Brain › RISK (through `terminal-organizer`) next to HAR + VIX. It is shown as a sizing scenario: exposure = 10 % / forecast annualised vol, capped at 1.5×. It is not a trade. Daily forecasts are frozen in `signals` and scored live for 6 months. Only after that does shortlist #9 (size by predicted vol, judged on drawdown) get its one trading trial.

**If it fails:** nothing goes in the terminal. No other GEX transforms, horizons or terms are tried. The vol-forecast line (HoA #1/#2/#6, F3, fragility) is closed. The next candidates are the Morgan Stanley term-premium test or the F1/F2 + HoA #3/#4 trade family.
