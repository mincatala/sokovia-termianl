# Edge board · 25 · Frozen spec, stage 1: calibration of small Polymarket markets (24 Dec 2026)

From 24-economics and 24-biases. Stage 1 measures relationships only; no strategy is built unless a cell passes.
Registered as the family line `_pm_niche_25` in `research/registry/trials.ndjson` (one trial per cell). Not investment advice.

## Priors (board)
Economics: ~25 % that a calibration gap exists, 3-5 % that it is tradable net. Red team: ~5 %.

## Sample
`pm_universe` (every closed binary market, Gamma keyset API) → `pm_universe_sample`: a **uniform** random sample of
10,000 markets resolved cleanly (first-outcome price 0 or 1). Uniform, so lifetime volume (known only at the end)
does not select the sample. Lifetime volume is never a regressor or filter. 12-hour prices (data-api v2).

## Snapshots and variables (known at the time)
* Snapshot s = closing time − 1, 7 or 30 days (the closing time is used as the deadline; markets whose deadline
  moved later than announced are a known bias toward «nothing happened»: reported, not corrected).
* p = last 12-hour price of the first outcome («Yes» or the first named outcome) with tk ≤ s. y = 1 if it won.
* Activity A = number of 12-hour steps with a price change since listing up to s (R2); age = days since the first
  price. Terciles of A computed within each closing half-year (so the cut is known at the time in a rolling sense).
* Stale flag: no price change in the 72 hours before s.
* R1 status quo: «action» = the question needs something to happen by a date (keywords frozen: will … by / before /
  reach / hit / above / below / win / announce / launch / release / pass / be (elected|appointed|confirmed)); else
  «other». R5: neg-risk market (part of a multi-outcome event) with p < 0.05.
* Price bins: 0-0.05, 0.05-0.15, 0.15-0.30, 0.30-0.50, 0.50-0.70, 0.70-0.85, 0.85-0.95, 0.95-1.

## Test per cell (bin × horizon × activity tercile; plus R1 and R5 cells)
gap = mean(y) − mean(p). Standard errors clustered by event (several markets of one event are not independent).
Discovery: closed before 1 Jul 2025; confirmation: after.
A cell **passes** only if: same sign in both halves; |gap| above the round-trip cost (8 c for p in 0.15-0.85,
6 c for 0.05-0.15 and 0.85-0.95; the tails below 0.05 or above 0.95 count only with a 4 c cost since a 2 c price
cannot pay a 4 c half-spread: the board excludes < 0.08 / > 0.92 from trading); p < 0.05 in both halves; at least
100 events in each half; and BH q 0.10 over all cells. Also reported without stale snapshots.

## If a cell passes → stage 2
Register a strategy (capital locked until resolution, annualised return vs T-bill + 3 points, fill cap min($100,
2 % of 7-day volume), today's fees on all trades, run at 1x and 2x the assumed spread), then check against 4-8 weeks
of live CLOB order books before anything is believed. Legal caveat (board 4): Polymarket may not be usable from Spain.
