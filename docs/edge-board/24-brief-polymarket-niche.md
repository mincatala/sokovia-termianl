# Edge board · 24 · Brief: niche and illiquid Polymarket markets (24 Dec 2026)

Pau: «mercados de predicción: muchos fondos no pueden entrar por regulación y la liquidez es pequeña; quedan los
mercados de nicho y poco líquidos. Vamos a por ello.» Thesis to steelman and attack: a retail trader can earn where
institutions cannot go, because capacity is small and the marginal bettor is a fan, not a professional.

## What we already know (H10-H17, all rejected; research/findings/H1*.md)
* Macro markets (CPI, payrolls, unemployment, Fed, ECB and other central banks): well calibrated; better than our
  own models on CPI (H10). Recalibration, pooling, m/m vs y/y, bucket overround, long shots, favourites the day
  before (H16, 821 non-US buckets) and 12-hour price moves (the reversal is the bid-ask bounce): all rejected.
* H16 calibration table (non-US macro): 0.60-0.75 priced won 0.455, 0.75-0.90 won 0.75 (favourites overpriced
  there, the opposite of the classic favourite-longshot bias), tails roughly fair.
* Bid-ask spread is the cost that kills small edges (H13, H17). We have **no historical order books**, only 12-hour
  prices (data-api v2 `prices-history`), so the cost of an illiquid market must be assumed, not measured.
* Fees: new markets carry taker fees by category (`feeType`, e.g. `tech_fees` with rate 0.05 × p(1−p) style
  schedule, taker only) — they must be in the cost model.

## New data (this session)
`pm_universe`: every closed binary market from the Gamma API (question, event, series, start/end/closed time,
volume, resolution, neg-risk flag, fee type). `pm_universe_prices`: 12-hour price history for a sample stratified by
volume decile × closing year. Volume is lifetime volume (known only at the end: a look-ahead trap if used as a filter).

## Ask (one file each, `docs/edge-board/24-<role>.md`, under ~700 words, no code)
1. **Who pays** in a niche market: fans (sports, entertainment, crypto tribes), long-dated hope bets, people who
   need to hedge, people who cannot short? Which mispricing should be largest where volume is small, and why
   would it survive (capital lock-up until resolution, no arbitrageur because size is tiny, resolution risk)?
2. **Relationships to measure first** (stage 1, not strategies): calibration (price vs outcome frequency) by
   volume bucket known at the time (e.g. volume to date, or days since listing), by time to resolution, by
   category (inferred from series/slug), by neg-risk multi-outcome vs single binary, by «Yes is the status quo» vs
   «Yes needs something to happen». State the exact construction so it can be registered.
3. **Biases:** lifetime volume as filter (look-ahead), markets cancelled or resolved 50/50, ambiguous resolution
   (UMA disputes), the 12-hour price being a last trade in a dead market (stale, not tradable), survivorship in the
   Gamma API, overlapping markets in one event (not independent), regime change as Polymarket grew (2020-2026),
   fees introduced later, capital lock-up (an annualised return, not per bet), and the spread we cannot see.
4. **Kill criteria** and the realistic cost model for a market with $1-10k volume.
