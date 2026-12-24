# Edge board · 18 · Flows: structural constraints, forced flows, slow macro (24 Dec 2026)

Thinking only: no data touched, no trial spent. Not investment advice. Every prior is a guess.

## 0. Lens and what I left out
**First principles.** A slow, public signal pays only if someone *must* trade whatever the price: a mandate, an index
rule, a margin limit. So every candidate below names its payer and a date or a constraint, not a forecast.
**Outside view.** Of 23 tested ideas, 0 passed. The ones that came closest had a mechanism but too few years (H2,
H19, H24). Prior for a published, calendar-driven forced-flow effect still holding after publication: about 15-25 %.
For a new slow directional macro signal: 3-5 %. So I propose no "claims → yields" or "dollar → X" ideas.
**Eligibility check (inversion).** The brief needs discovery to 2018 **and** confirmation 2019-2026. Binance funding
(2020+), Hyperliquid (2023+), stablecoins (2018+) and Polymarket cannot be in the discovery window, so no crypto or
Polymarket candidate can be valid by this definition. Treasury auction concession (board 7) needs auction dates we do
not hold. Both are dropped. I submit three candidates, because BH punishes breadth.

## C1 · Month-end rebalancing reversal (stocks vs bonds) — the bet
* **X:** month-to-date return of ^GSPC minus that of a 10-year bond proxy, from the last close of the previous month
  to the close of trading day −6 (6 sessions before month end). Bond return = −7 × ΔDGS10 + DGS10(prev)/252 per day
  (duration fixed at 7). X is known at the close of day −6.
* **Y:** the same stocks-minus-bonds return from the close of day −6 to the month's last close.
* **Horizon:** 5 sessions, monthly, non-overlapping. **Sign:** negative (a big equity month is followed by stocks
  lagging bonds into month end).
* **Sample:** 1990-01 to 2026-11. First fit 1990-1999; discovery OOS 2000-2018 (228 months); confirmation 2019-2026
  (~95 months).
* **Skill:** expanding OLS of Y on X, refit each month. OOS R² against the naive forecast = expanding mean of Y.
  Valid if OOS R² > 0 and the slope is negative in both windows.
* **Mechanism and loser:** pensions, balanced and target-date funds rebalance to fixed weights on a calendar (policy
  bands). They sell the asset that rose, at a known time, regardless of price. They accept it because tracking
  their policy weights matters more to them than a few basis points. Faster desks front-run it, which is why the
  window opens at day −6, not on the last day.
* **Prior:** 22 %. **Kill:** OOS R² ≤ 0 in either window, or the slope positive in either, or the effect appears only
  in quarter-end months (fewer than 30 events per window).

## C2 · Index roll window widens the energy calendar spread (curve shape)
* **X:** a calendar flag for business days 1-5 of each month (the days just before and at the start of the GSCI/BCOM
  roll window, business days 5-9).
* **Y:** change in the relative calendar spread s = (C2 − C1)/C2 from the close of business day 0 (the prior month's
  last session) to the close of business day 5. This is compared with the average 5-day Δs over the other days of the
  month (benchmark: normal carry drift). The months are pooled over every energy contract held in `eia_futures`.
  Months where C1 changes contract inside the window are dropped. The window is fixed and matches
  `9-ideas-data.md` #1, so it is not a new variant.
* **Horizon:** 5 business days, monthly. **Sign:** positive (contango widens and backwardation narrows).
* **Sample:** 1991 (GSCI launch) to Apr 2024. Discovery 1991-2018, confirmation 2019-Apr 2024 (~64 months × contracts).
* **Skill:** mean(Y window − Y other) > 0, re-estimated as an expanding mean, beating a naive forecast of zero.
  The pooled t uses clustered errors by month.
* **Mechanism and loser:** passive commodity index funds (and the ETNs that copy them) must roll on published days.
  Their mandate is to replicate the index. They sell C1 and buy C2 knowing the date is public. Loser: their holders,
  through the roll cost.
* **Why it may be gone:** Mou (2010) published it, and many indices now roll on flexible or "enhanced" schedules.
* **Prior:** 18 %. **Kill:** mean ≤ 0 in confirmation, or the sign holds only before 2011.

## C3 · CFTC crowding → tail asymmetry against the crowd (risk target)
* **X:** for each CFTC legacy market we hold with a daily price (at least ES/^GSPC, UST10/DGS10 sign-flipped,
  gold/GC=F, WTI/C1, EUR, JPY), compute non-commercial net / open interest. Take its percentile p over the trailing 156
  weeks. Crowding C = |2p − 1|, crowd side d = sign(p − 0.5). The data are known at Friday's publication, so the
  first usable close is Monday's.
* **Y:** over the next 20 sessions, log(downside semivariance against the crowd / semivariance with the crowd), using
  daily returns multiplied by −d.
* **Horizon:** 20 sessions, sampled every 4 weeks (non-overlapping), pooled panel. **Sign:** positive in C.
* **Sample:** 1993-2018 discovery, 2019-2026 confirmation.
* **Skill:** expanding pooled OLS of Y on C, against a naive forecast = the expanding mean of Y. OOS R² > 0 in both
  windows.
* **Mechanism and loser:** crowded leveraged speculators face margin and stop-loss limits. A shock against them forces
  them to sell together, so the tail on their side is fatter. They accept it because the position carries before the
  shock. This is a risk relationship, not alpha, and it differs from H6, which tested the *mean* (contrarian).
* **Prior:** 15 %. **Kill:** OOS R² ≤ 0 in either window, or the slope driven by one market (it fails when that
  market is left out).

## Pre-mortem (12 months on, all failed)
1. Published calendar effects were front-run into noise. C1 and C2 had the right sign before 2010 and none after.
2. Power: confirmation has 64-95 events. An honest effect of 10-15 bp per event cannot clear BH at that size.
3. The bond proxy or contract-roll handling added error that we only found after the run. The fix: check
   `test_lookahead.py` and the contract identity before the run, not after.

**Bias check.** Rebalancing is a good story (narrative fallacy), and C3 risks calling a risk premium a skill. Neither
gets a strategy unless it is valid first. **Second-order:** if C1 holds, it is already known to bank desks.
The risk is that it is smaller than the cost, not that it vanishes.

## The one I would bet on
**C1.** It has the largest forced payer (several trillion dollars in rules-based balanced and target-date money), data
since 1990 on both sides of the split, a single fixed window, and a payer that does not go away when it is
published, because the constraint is the mandate itself. Prior 22 %.
