# Edge board · 18 · Risk relationships (24 Dec 2026)

Lens: risk, not return. Not investment advice. No data was looked at to write this.

## First principles and base rate
Risk relationships rarely have a "loser". They hold because of how shocks reach prices (scheduled information, the
mix of inflation and growth shocks, funding constraints), and nobody can arbitrage them away: knowing that variance
will be high does not make it lower. So the base rate is much better than for return signs. Persistence of
volatility and correlation replicates almost always. A predictor that adds to persistence replicates perhaps 25-35 %
of the time (guess). **Bayesian update from the 23 rejections:** they were return-sign tests against a strict gate,
so they say little about risk targets. The exception is H23, which found that GEX, OpEx and fragility add nothing to
HAR + VIX. That lowers my prior on anything that tries to "beat VIX on variance", so the candidates below avoid that
target. **Inversion:** to guarantee failure, sweep windows and thresholds, pick CPI or core CPI after looking, or
benchmark against a straw man. Each candidate therefore has one config, fixed here, against the persistence benchmark
that is hardest to beat.

## R1 · Inflation regime → sign of the stock-bond correlation (the one I would bet on)
* **X:** CPI y/y in %, from CPIAUCNSA (NSA CPI, never revised, so it is point in time). At month end m we use the
  value for m−1, because CPI comes out mid-month. The pre-2008 history is one free FRED download. It is an input,
  not a look at Y, so it costs no trial.
* **Y:** the Pearson correlation of daily ^GSPC log returns with daily −ΔDGS10 (a bond-return proxy), over the next
  126 trading days. Sampled at month end.
* **Horizon:** 6 months. **Sample:** 1962/1970-2026. The out-of-sample run starts in 1980 after a 10-year burn-in.
  Discovery runs to 2018, confirmation is 2019-2026.
* **Model vs naive:** expanding OLS, Y = a + b·ρ₂₅₂ + c·CPI, against the naive model Y = a + b·ρ₂₅₂, where ρ₂₅₂ is the
  trailing 252-day correlation. **Skill:** cut in out-of-sample MSE, Diebold-Mariano test with HAC lag 6.
* **Sign:** c > 0 (higher inflation → stocks and bonds fall together).
* **Mechanism:** bonds hedge equities when growth shocks dominate. When inflation shocks dominate, they hit both
  assets through the policy rate (1970s-1997 positive, 1998-2020 negative, 2022 flip). Nobody loses alpha here.
  The people who pay are fixed-weight 60/40 and risk-parity books that assume the hedge always works. Strategy use:
  the size of the bond hedge, or the equity:bond risk budget by regime.
* **Prior that it is valid: 0.35** (guess).
* **Kill:** c ≤ 0 in either period, or the MSE cut is under 3 % in either period, or the confirmation DM p is above 0.10.

## R2 · Scheduled releases → variance of the 2-year yield
* **X:** a dummy = 1 on first-print release days for payrolls or CPI. The dates come from ALFRED `realtime_start`.
  The BLS calendar is public months ahead, so the dummy is known before the day.
* **Y:** (ΔDGS2_t)² in bp², for the same day.
* **Horizon:** 1 day. **Sample:** 1999-2026. Discovery runs to 2018, confirmation is 2019-2026.
* **Model vs naive:** a log-HAR on 1/5/22-day mean squared changes plus the dummy, against the same log-HAR without
  it. **Skill:** cut in out-of-sample QLIKE, DM test.
* **Sign:** dummy > 0. I expect the variance ratio to be about 1.5-2.5× (guess).
* **Mechanism:** public information is resolved at 08:30 ET on known days (Jones-Lamont-Lumsdaine). Again no loser.
  It is a sizing input: cut the risk of a rates book, or widen stops, on those days. H3 already saw the release-day
  move in the 2y.
* **Prior: 0.75.** It is close to certain, and that is the point. Under BH, one very small p-value makes the
  thresholds for the other candidates easier to meet. It is not alpha on its own ("true but not tradable", stated
  up front).
* **Kill:** variance ratio under 1.2 in either period, or DM p above 0.05.

## R3 · Credit underperformance → equity left tail, beyond VIX
* **X:** log total return of HYG minus that of IEF over the trailing 63 days (adjusted closes), with an expanding z-score.
* **Y:** 1 if SPY's maximum drawdown over the next 21 trading days is at least 7 %, measured from the close at t to
  the lowest close from t+1 to t+21.
* **Horizon:** 21 days. **Sample:** 2007-2026, sampled weekly. The out-of-sample run starts in 2010. Discovery runs
  to 2018, confirmation is 2019-2026. Overlapping windows, so block bootstrap.
* **Model vs naive:** expanding logit, Y ~ log VIX + X, against Y ~ log VIX. **Skill:** cut in out-of-sample Brier score.
* **Sign:** the coefficient on X is negative (credit lagging → more drawdowns).
* **Mechanism:** constrained credit holders (banks, insurers, high-yield funds with outflows) price default and
  funding stress first, through the leverage cycle (Adrian-Shin). Equity option sellers anchor to the level of
  realised volatility.
* **Prior: 0.12.** H23 says VIX is hard to beat, and there are only about 10 independent drawdown episodes.
* **Kill:** sign flips in either period, or the Brier cut is under 1 % in either period.

## Pre-mortem (12 months on, it failed)
1. **R1:** the confirmation period holds one flip (2021-22) and about 15 independent half-years, so DM is not
   significant even if the effect is real.
2. **R1:** ρ₂₅₂ already captures the regime, and inflation only helps at the 2-3 turning points in 60 years.
3. **The board as a whole:** the other lenses submit many weak candidates and BH dilutes R1. Keep the board's total
   small.

## Red team on the focus
* **Steelman:** risk is predictable, risk relationships have mechanisms, and they feed sizing, which is where
  H7 and H18 already showed value.
* **Attack 1:** R1 is really "two regimes", not 700 observations. The effective sample is tiny, and the 1970s-90s
  link may be a property of that Fed.
* **Attack 2:** every risk-parity desk already knows this. If it is valid, it is a tool, not an edge. The strategy
  step must then show a better Sharpe or a smaller drawdown at equal exposure, which is a separate test.
* **Bias check:** narrative fallacy (2022 makes R1 feel obvious), and mistaking a risk fact for skill.

## The one I would bet on
**R1.** It has a mechanism, 60 years of data, a hard benchmark, and a direct use: sizing the bond hedge and the
risk-parity weights. R2 is the safer pass but says less.
