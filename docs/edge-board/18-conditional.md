# Edge board · 18 · What the linear scan missed: conditional candidates (24 Dec 2026)

Lens: threshold, regime-conditional, event-time and relative targets. Every condition below is fixed by theory
before anyone looks at the data. Not investment advice.

## Starting point (outside view, Bayesian update)
* **Base rate.** A conditional *directional* return rule found by one retail researcher on public daily data, and
  still holding out of sample in a second period: about 5-10 % (my guess). A conditional *risk* relation (vol,
  correlation) tested against an honest persistence benchmark: about 35-50 %, because risk clusters and moves slowly.
* **What 23 rejections tell us.** They say more about the ideas than about the gate. Directional public signals: 0
  of about 20 passed. Risk claims: 3 of 3 were *true* (GEX gives the range, VRP is real, release days move the 2y),
  but the one that had to beat a strong naive model (H23 against HAR + VIX) failed. So the real hurdle is the
  benchmark, not the sign. I build every candidate so that the naive model already holds the obvious information.
* **Inversion: how we would make sure we fail.** Choose thresholds after looking. Use assets that close at different
  times (country ETFs with foreign underlyings). Use a weak naive model (it "passes" but adds nothing). Pick a
  condition that fires once in 2019-2026. Submit many candidates and lose BH power. The three below avoid all five.
  A fourth one I am dropping before any test shows the last two failure modes.

## C1 · Stress lifts future sector correlation (risk, regime-conditional) — the bet
* **X:** `ln(VIX_t / median(VIX_{t-251..t}))`, VIX close (FRED VIXCLS / ^VIX).
* **Y:** the average pairwise Pearson correlation of daily log returns of the 9 original Select Sector SPDRs (XLB XLE
  XLF XLI XLK XLP XLU XLV XLY) over days t+1..t+21. All of them trade on the same US exchange and close at the same
  time, so there is no stale-close bias.
* **Model:** `fisherz(Y) = a + b·fisherz(C21_t) + c·fisherz(C126_t) + d·X`. C21 and C126 are the trailing 21-day and
  126-day average pairwise correlations. Expanding OLS, re-fitted monthly, scored on non-overlapping 21-day points.
* **Naive:** the same model without X (pure persistence).
* **Skill:** OOS MSE ratio model/naive ≤ 0.97 and a Diebold-Mariano test with HAC errors, p < 0.05, in each period.
* **Sample and horizon:** 21 trading days. Discovery 1999-2018 (2000-02, 2008, 2011, 2015, 2018). Confirmation
  2019-2026 (2020, 2022, Apr 2025).
* **Sign:** d > 0.
* **Mechanism (risk bearing, not alpha):** in stress one common factor swamps the sector-specific news. Levered
  holders deleverage across the board (Brunnermeier-Pedersen funding spirals), so diversification shrinks just when
  it is needed. VIX looks forward. Trailing correlation looks back and lags by weeks. The "loser" is anyone who sizes
  risk on trailing correlation (sector-diversified books, naive risk parity).
* **Steelman:** this is H23's lesson turned around. There VIX was the benchmark that killed the add-ons. Here VIX is
  the add-on. **Red team:** (1) Forbes-Rigobon: correlation rises mechanically with vol. That is true, but it is still
  risk you can forecast, which the brief allows. (2) C21 may already react fast enough, leaving X nothing to add.
  (3) **Second-order:** Cboe implied correlation already prices this, so it is a risk tool and not a trade.
* **Prior:** 0.45.
* **Kill:** d ≤ 0, or MSE ratio > 0.97, or DM p ≥ 0.05 in either period.

## C2 · Calendar rebalancing by balanced funds (structural constraint, event-time, relative target)
* **X:** the return of SPY minus IEF (adjusted closes) from the last close of the previous month to the close 4
  trading days before month-end (T−4).
* **Y:** SPY minus IEF from the T−4 close to the close of the last trading day of the month (3 sessions).
* **Model:** `Y = b·X`, expanding OLS.
* **Naive:** a forecast of zero.
* **Skill:** OOS R² > 0 against zero, and sign accuracy > 50 % with a binomial test p < 0.10, in each period.
* **Sample:** monthly, every month (quarter-ends get no weight of their own, since that would be a second test).
  Discovery 2002-2018 (about 200 events). Confirmation 2019-2026 (about 95).
* **Sign:** b < 0.
* **Mechanism:** pensions, balanced and target-date funds are required by their mandates to return to policy
  weights on a calendar. They accept the cost because tracking their policy weights matters more to them than a few
  basis points. Why it is not arbitraged away: the capacity is small, and front-runners are known to trade it, which
  may already have pulled the effect before T−4.
* **Red team:** the effect is likely 10-20 bp against a 3-day spread volatility of about 2 % (a guess). With 95
  events the confirmation test has little power.
* **Prior:** 0.15.
* **Kill:** b ≥ 0 or OOS R² ≤ 0 in either period.

## C3 · The stock-bond correlation depends on the rate regime (regime interaction)
* **X:** DGS10 level at t.
* **Y:** the correlation over the next 126 days between ^GSPC daily returns and −ΔDGS10 (a bond-return proxy).
* **Model:** `Y = a + b·C126_t + c·X`, expanding, sampled at month-ends with HAC errors.
* **Naive:** without X.
* **Skill:** OOS MSE ratio < 1 and DM p < 0.05 in each period.
* **Sample:** discovery 1970-2018, confirmation 2019-2026.
* **Sign:** c > 0 (higher yields go with a more positive stock-bond return correlation).
* **Mechanism:** when inflation and discount-rate shocks dominate, stocks and bonds fall together. When growth
  shocks dominate, bonds hedge (Campbell-Pflueger-Viceira). The loser is the 60/40 and risk-parity holder who
  assumes bonds will hedge.
* **Red team:** the right X is realised inflation. CPIAUCNS is not in our files (it is never revised, so one free
  fetch would fix that, but it is outside the brief). The yield level lags: the flip in 2021-22 came while the 10y
  was still below 2 %.
* **Prior:** 0.25.
* **Kill:** c ≤ 0 or MSE ratio ≥ 1 in either period.

## Dropped before testing
**Claims threshold → SPY left tail at 13 weeks** (4-week average claims ≥ 20 % above their 26-week low, against
the base rate of drawdowns). The mechanism is sound, but the trigger fires about once in 2019-2026 (2020). The test
would have almost no power, and it would dilute BH for the other three. Crypto conditionals also fail the
definition: they have no data before 2018.

## Pre-mortem (12 months on, all failed)
1. In C1, C21 already absorbed the stress: X added under 3 % to MSE, as in H23.
2. C2 had been arbitraged into the days before T−4, so the confirmation sign was zero.
3. C3's X lagged the regime change, and the 2022 flip counted against it.

## The bet
**C1.** It has the highest power (28 years of daily data, about 330 non-overlapping points), a risk target, a
mechanism that does not need anyone to be irrational, and a strong naive benchmark, so a pass would mean something.
If only one is submitted, BH at q = 0.10 is just its own p < 0.10. The honest use is a better correlation input to
Brain › RISK, not a trade.
