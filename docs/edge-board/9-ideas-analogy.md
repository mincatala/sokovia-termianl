# Edge board · 9 · US markets and macro: ideas by analogy, reframing and inversion (24 Dec 2026)

Thinking only: no data touched, no trial spent. Builds on `00-recap.md` and `8-us-sintesis.md`. Excludes H1-H21b and the
three tests already in 8 (month-end rebalancing, auction concession, post-FOMC drift). Not investment advice.

**Read this first.** 221 trials are already booked. Every idea below costs at least one more trial and makes the DSR bar higher for all the others.
So this is a menu, not a queue: pick at most 5, fix each config before looking at any data, and book every run. Expression from Spain:
CME micro futures (MES, M2K, 10Y micro yield, MGC). The ETFs below are backtest proxies only. All priors are guesses for
"OOS net Sharpe ≥ 0.3, or a clear drawdown cut against the benchmark named".

Format: **analogy/reframe** · US version · data · one config · prior · how it could be fooling us.

## A. Borrowed from other fields

1. **Closing-line value (sports betting)** · Score a forecast by whether the market later moves *toward* it, not only by how it resolves. If this works it shrinks the "500 calls" problem from 8 and judges Pau/Sokovia in weeks. · `pm_*` 12 h prices + H10 forecasts (already built). · CLV = (price 24 h before release − price at call) × sign(Sokovia − price at call); test mean CLV > 0 by bootstrap. Diagnostic, not a trade. · 20 % · The price drifts toward the outcome anyway, and Sokovia leans the same way as recent prints.

2. **Insurer re-entering after a catastrophe (hard market)** · After a vol spike, equity risk is repriced high. Long S&P only when ^VIX was > 30 in the last 20 days and its 5-day change is < 0. · `yahoo_daily` ^GSPC, ^VIX if present (else 20-day realised vol > 35 %). · Daily, close-to-next-close, against exposure-matched buy and hold, 1990+. · 12 % · About 8 independent episodes, with 2008-09 and 2020 driving everything. It is a risk premium, not skill.

3. **Epidemic curve: growth of growth** · The onset of a claims "outbreak" shows in acceleration before the level does. Long 10y duration when the 13-week % change of 4-week-average initial claims is > +15 %, else flat. · `fred_weekly` ICSA, DGS10 → 10y futures return proxy (IEF). · Weekly, signal known Thursday, trade Friday close. · 10 % · Three or four recessions. Weekly claims are revised, and we only have first prints if ALFRED holds them.

4. **Weather ensemble spread** · When forecasters disagree, outcomes are more volatile. Disagreement between the NY Fed probit and the CFNAI logit (both inputs to the grade-A recession model) → next month's S&P realised vol. · `fred_*`, `fredlong.json`. · Vol-target S&P at 12 %, with the target halved when |probit − logit| is in its top expanding tercile. Benchmark = plain 12 % vol target. · 10 % · CFNAI is revised data (look-ahead), and the spread is just a proxy for "recession scare".

5. **Poker: exploit the predictable player (vol-target funds)** · Vol-target money must sell after realised vol jumps, with a known lag. Simulated flow = Δ(1/σ20) of S&P exposure. Signal: on days in the bottom 5 % of simulated flow (forced selling), go long S&P for 3 days. · `yahoo_daily` ^GSPC. · Close-to-close, 2005+, against exposure-matched long. · 12 % · Flow is built from price, so this may just be short-term reversal under a new name. The placebo must be "same rule, plain 1-day return extremes".

6. **Poker II: the CTA herd** · Simulate a standard 20/60/120-day trend book on S&P, 10y, gold and the dollar. When the simulated position *flips sign*, the herd trades over the next days. Short-horizon continuation, t+1 to t+3, in the flip direction. · `yahoo_daily`, `fred_daily`. · Equal risk, 2008+. · 10 % · Overlaps H7 (more trials in the same family). Real CTAs smooth their signals, so flip days are blurred.

7. **Predator-prey crowding (ecology)** · Risk parity is the prey of rising stock-bond correlation: when it turns positive, both legs get cut together. Hold 60/40 only when the 60-day SPY-IEF correlation is < 0, else 60 % cash. · `yahoo_daily`. · Monthly rebalance. Target = max drawdown and Sharpe against 60/40. · 15 % · 2022 alone may carry it. The correlation regime was positive for decades before 2000.

8. **Dark pools as quiet predators** · DIX (dark-pool short volume) is in our data and was never tested. SqueezeMetrics claims high DIX leads S&P higher over 60 days. · `squeeze_gex`. · Long MES proxy when the 5-day DIX z-score is > +1, scored only after the 2017 publication. · 12 % · Published. Overlapping 60-day windows inflate t-stats (use non-overlapping blocks).

## B. Reframing the target

9. **Turn the "true but not tradable" fact into a vol filter** · GEX predicts the next day's range (H4, rank corr −0.52). Use it to set *size*, not direction. · `squeeze_gex`, ^GSPC. · Vol target where the forecast = 0.7 × σ20 + 0.3 × (σ20 scaled by the GEX-z decile's historical range ratio, expanding). Benchmark = plain σ20 vol target. · 25 % (vol is easier to forecast than returns) · The gain may be real but tiny (Sharpe +0.05), so it fails the gate on power, not truth.

10. **Bond hedge only when it hedges (inverting "Treasuries protect equities")** · Hold SPY + IEF when core CPI y/y (first print, ALFRED) is < 3 %. Otherwise hold SPY + GLD/cash. · `alfred_releases`, `yahoo_daily`. · Monthly, publication lag respected. Target = drawdown against SPY + IEF. · 18 % · Only two inflation regimes since 1970 (the 70s and 2021-23). Gold is a 2022-24 hindsight pick, so fix the alternative as cash.

11. **Trend, only in the right regime** · Run H7 unchanged, but on only when the HMM's *filtered* probability of the "high inflation" states is > 0.5. · H7 code + `buildRegime` re-estimated with an expanding window. · Child of H7, one config. · 8 % · An HMM fitted on full history leaks the future. Regime filters are the easiest way to overfit.

12. **Absorption ratio as a fragility alarm (correlation breaks)** · When the first few PCA components explain a sudden extra share of variance, drawdowns follow (Kritzman 2010). · 20 ETFs in `yahoo_daily`. · Cut S&P exposure to 50 % when the 15-day change in AR is > +1σ, 2011+ (after publication). · 10 % · Few crashes. AR spikes *with* falls, not before them.

13. **Time the exit, not the entry** · Keep H7's entries but exit any position when its 10-day realised vol is > 2× its 1-year median. · H7 data. · Child of H7. · 8 % · Vol-scaling already does this, so you get a duplicate effect and a spent trial.

14. **When not to trade (pivot drift)** · After the *first* Fed cut of a cycle, long 10y duration for 9 months; after the first hike, flat. · `fred_daily` DFF/DFEDTAR, DGS10, 1984+. · Event study, about 8 cycles. · 8 % · n ≈ 8, and the start date can only be dated with hindsight unless it comes from the announcement.

## C. Inversion: "everyone believes", is it false?

15. **"No-news moves are information" → steam vs noise** · Large 2y moves on days with no scheduled release reverse; moves on release days persist (news vs no-news, Chan 2003). · `fred_daily` DGS2, release dates from ALFRED. · When |Δ2y| > 2σ with no release, fade it over 5 days. · 12 % · Fed speakers are unscheduled news. Daily yields are not tradable prices (use futures-proxy returns).

16. **"Revisions are noise"** · The payroll revision is predictable from claims/ADP, and the 2y reacts on the next NFP day to the revision, not only the headline. · `alfred_releases`. · Sign of predicted revision → 2y move on NFP day (open known, close used). · 7 % · H3 family (no drift after the close). It moves inside the day, the same "true but not tradable" trap.

17. **"Refining margins are random" → crack spread mean reversion** · The 3-2-1 crack, deseasonalised, reverts as refiners respond (predator-prey). · `eia_futures` CL, RB, HO 1983-2024. · Short the crack when z > 2 over 52 weeks, 1-month hold. · 12 % · Data ends Apr 2024. No micro contract for RB/HO from Spain, so it is not tradable for Pau.

## Picks
Favourites (cheapest information per trial): **1** (CLV, fixes the speed problem in 8's judgement log), **9** (GEX → size), **5** (vol-target flow), **10** (inflation-gated bond hedge), **8** (DIX post-2017). Kill rule fixed now: if none of the five passes with one config each, close the "re-use what we hold" line and only the judgement log and 8's three tests remain.
