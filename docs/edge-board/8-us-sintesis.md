# Edge board · 8 · US markets and macro: the thinkers' answer (24 Dec 2026)

Pau prefers US markets and macro over the Spanish/EU niches of `6-sintesis.md`. Three thinking-only members
(`7-us-forced-flows.md`, `7-us-macro-info.md`, `7-us-redteam.md`) re-thought the question. No data touched, no trial spent.
Not investment advice.

## Where US/macro edge can and cannot be
* **Closed:** anything about the next print or the next days. Prices and consensus already hold it (H3, H10, H11, H15).
* **Open, but small:** traders who must trade on a known date whatever the price (forced flows), and drifts over
  weeks, not days. Each is published, so it is scored only on the years after publication. Prior ~15 % each to
  be worth a net Sharpe ≥ 0.3 (guess); value at CME micro-futures size roughly €200-1,500 a year each (guess).
* **What survives every lens:** Pau's own calibrated judgement on macro questions 4-26 weeks out (Fed path,
  recession, inflation thresholds), scored against the market price at the time of the call. The terminal and the
  Sokovia models are inputs, not the signal. Prior of skill 5-10 % (guess), but it is the only line that fits
  "hay que pensar" and the cheapest to test.
* **Expression from Spain:** CME micro futures (US-listed ETFs are blocked for EU retail without a KID).

## The plan
1. **Frozen judgement log, from January.** About 5 calls a week, each with market, Sokovia and Pau probabilities
   and one line of reason, hash-chained before the event (same mechanism as `signals.ndjson`). Only calls where
   Pau differs from the market by ≥ 10 points count. Scored by Brier/log score: Pau vs market, Pau vs Sokovia,
   and the weight on Pau when pooled. **Kill:** by 31 Mar 2027 fewer than 25 resolved disagreements, or no better
   than the market. A pass only earns a run to 200 calls before any money.
2. **Three forced-flow / slow-drift tests, one config each, fixed now, then stop:**
   * **Month-end rebalancing:** after an extreme stocks-vs-bonds month, the move partly reverses from day -5 to the
     last close (pensions must rebalance). 2015-2026 only.
   * **Treasury auction concession:** the 10y yield rises in the 5 days before 10y/30y auctions and falls after,
     more for larger auctions (dealers must absorb supply). 2014-2026; one free download (fiscaldata.treasury.gov).
   * **Post-FOMC drift:** 20-day 2y move after Fed meetings in the direction of the day's move (~220 meetings),
     booked as a child of H3 so the trial count catches it.
   A null on all three closes the US macro-information line.
3. **Diagnostic only:** does the recession model (grade A) predict the Fed-path error beyond the Kim-Wright
   premium? Killed if the sign flips when any single easing cycle is dropped.
4. Gate measurement and fixes (`6-sintesis.md` step 1) still come first; stop date 30 June 2027 still holds.

## Traps (look like edge, are not)
Fed funds futures "over-pricing hikes" (term premium), short vol, trend, the inversion-recession trade,
post-release drift (H3), COT, GEX direction (H4), "Fed liquidity drives the S&P", pre-FOMC drift (published,
largely gone), Polymarket release buckets (H10-H17).

## Is item 1 profitable? (simulation, `tools/sim_judgement_log.py`, synthetic, 0 trials)
Model: the market price p is calibrated; the true probability is p + w·(Pau − p), where **w** is how much weight
Pau deserves next to the market (H11 found w = 0.10-0.15 for the Sokovia models). Bet one contract on the side of
Pau whenever he differs by 10-25 points, held to resolution, cost 1-2 cents.

| w (weight on Pau) | Net EV per $1 contract, 2 c / 1 c | Power (t > 1.96) at 25 · 60 · 130 · 500 · 1000 calls, 2 c |
|---|---|---|
| 0.10 (like Sokovia) | -0.1 c / +0.6 c | 3 % at every n: **not profitable** |
| 0.20 | +1.4 c / +2.4 c | 5 · 5 · 6 · 12 · 17 % |
| 0.30 | +3.1 c / +4.2 c | 8 · 8 · 13 · 34 · 61 % |
| 0.50 | +6.6 c / +7.8 c | 12 · 22 · 40 · 91 · 100 % |

* **Break-even:** w ≈ 0.12 at 2 cents. Pau has to be clearly more informative than our models (w ≥ 0.2-0.3) to earn anything worth the time.
* **Size (guess):** €100 per call, ~130 disagreement calls a year → about €350/yr at w = 0.2, €800 at 0.3, €1,700 at 0.5, before tax.
* **Time to know:** even at w = 0.5 (very skilled), 25 calls detect it only 12 % of the time; it takes about 500 calls (~4 years at 130 a year). So the 31 March kill rule can only catch obvious lack of skill, never confirm skill.
* **Faster:** score every call by Brier against the market (not only disagreements), and add more short questions that resolve within weeks (20+ a week), so the sample grows 4× faster.
