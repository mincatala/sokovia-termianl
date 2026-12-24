# Edge board · 7 · US markets and macro: steelman, red team, pre-mortem

24 Dec 2026. Thinking only: no data touched, no trials spent. Probabilities are guesses unless a finding is cited. Not investment advice.

## 1. Steelman: why the US can still work for one patient person
* **Depth and cost.** Micro futures (MES, MNQ, 2y/10y, gold, crude) and listed options cost a few dollars per trade and fill at any size Pau will ever trade. Execution cost is lowest here.
* **The best free data on earth.** FRED, ALFRED vintages, Treasury, NY Fed, CFTC, EIA. We already hold release models that beat naive forecasts and a recession model graded A (Brier 0.127 vs 0.165).
* **Structural freedom.** No benchmark, no quarterly report, no VaR desk, no redemptions. Funds must cut risk after drawdowns and when volatility spikes (vol targeting, CTA stops, risk-parity rebalancing). Pau does not have to.
* **Event concentration.** A small share of days (FOMC, CPI, payrolls) carries much of the year's rate and index variance. A person who studies about 30 events a year can go deep where a generalist goes wide.
* **Horizon.** Most professional money is judged over months. Calls that take 6 to 18 months to resolve (recession, the Fed's path in 2027) have fewer competitors per euro.

## 2. Red team
* **Free data is free for everyone.** FRED is the most-read macro database in the world. H3 showed that release information is priced *on the day* (the 2y moves with our surprise proxy, corr 0.21, then no drift). H10/H11: Polymarket was better calibrated than Sokovia (Brier 0.093 vs 0.110). We forecast well, but not better than the price.
* **"Patience" is mostly a risk premium.** Being paid to hold through drawdowns that funds cannot sit through is real money, but it is liquidity or crash insurance being sold. That is a premium, not alpha. It pays most of the time and then takes years of gains in one week. H7 and the curve-inversion recession specs (lost to the base rate in 2022-24) show how fast "the patient view" turns into "wrong for two years".
* **Event concentration cuts both ways.** About 30 events a year means about 30 samples a year. A real small edge (Sharpe 0.3-0.5) cannot be told apart from luck for 5 to 10 years. The gate will reject it, and so will Pau's nerves.
* **Access from Spain.** PRIIPs rules stop retail clients from buying US-domiciled ETFs. Only futures, options and UCITS copies are left, so some "US" ideas cannot even be traded as tested.
* **Behaviour is the real payer, and Pau is in that pool too.** The edge that comes from holding when others are forced to sell only works if Pau himself does not sell at the bottom. That has never been tested.

## 3. What survives both
Not a mechanical public signal: those are what 221 trials have been spent on. The one kind that survives is **calibrated judgement on medium-horizon macro questions (4 to 26 weeks), scored against the market price at the moment of the call**, using the terminal as the inputs and not as the signal. Why it survives:
* It names a loser: whoever sets the price on questions where attention is thin (Fed path two or three meetings out, recession or unemployment-rate thresholds, multi-month inflation), not the release-day buckets where H10-H17 met professional market makers.
* It uses Pau's real advantages (horizon, no mandate, "hay que pensar") and our A-grade recession and release models as a prior he can depart from.
* It is cheap to falsify, needs no trades, and spends no DSR budget, because it is a forecasting record and not a backtest.

Honest prior that Pau's departures from the market have positive skill: **about 5-10 %** (a guess; superforecaster-level skill is rare, and liquid macro prices are hard to beat). It is low, but it is the only line where a positive result would be *his* edge and not a premium.

## 4. The single experiment (to 31 Mar 2027, about 13 weeks)
**Frozen disagreement log.** About 5 calls a week, each written *before* it can be known, in an append-only file (hash-chained like `signals.ndjson`). Fields: time, question, resolution date, market probability (Polymarket, fed funds futures or consensus-implied), Sokovia model probability, **Pau's probability**, a one-line reason.
* Mix of horizons: at least half must resolve inside 13 weeks, so the test does not wait on itself.
* Three scores (log score and Brier): Pau vs market, Pau vs Sokovia, and the weight on Pau in a market + model + Pau pool (H11 gave the model only 10-15 %).
* What counts is the **disagreement set** (|Pau − market| ≥ 10 pp). Agreeing with the market scores a tie and proves nothing.

**Kill criteria, fixed now:** by 31 Mar, if fewer than 25 disagreement calls have resolved, the habit failed: stop. If the mean log-score gain vs market on the disagreement set is ≤ 0, stop the judgement line. If it is positive, that is *not* proof (25-50 calls are too few). It only earns a run to 200 calls before any money. If Pau beats Sokovia but not the market, keep him as an editor of the models, not as a source of edge.

## 5. Pre-mortem (Dec 2027, the US line failed)
1. **The DSR budget went on US textbook variants again** (40 %): "one more" drift, curve or COT test, and each made the next one harder.
2. **A premium got booked as skill** (35 %): short vol, curve carry or "buy the forced-selling dip" made money for months, then one stress week took it back, or Pau sold at the bottom.
3. **The log rotted** (35 %): calls written after the news, only easy calls, too few disagreements, or nothing frozen at all.

## 6. Traps (look like edge, are not)
* Fed funds futures "over-pricing hikes": a term premium, and H15 found futures well calibrated.
* Selling VIX, put-writing, short gamma: a crash premium.
* Trend / CTA on futures: H7, risk reduction rather than return.
* Curve inversion → recession → short stocks: lost to the base rate (v49).
* Drift after releases (H3), COT contrarian (H6), GEX direction (H4: it predicts range, not direction).
* "Fed net liquidity drives the S&P": two trending series, a spurious fit.
* Pre-FOMC drift, turn of the month, auction concessions: published, decayed, or taken by dealers within hours.
* Polymarket release buckets: H10-H17, where the market maker is the one who gets paid.
* Curve roll-down "carry": a term premium.
