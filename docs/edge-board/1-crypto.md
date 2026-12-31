# Edge board · 1 · Crypto-native quant seat

24 Dec 2026. Position paper, not a test: no gate runs, no new trials, no backtest returns. Only descriptive counts
from `research-hist/` and the recorder code. Not investment advice.

## Thesis
In crypto we keep finding signals that are **true but sit inside the spread**: H21 (1 h IC −0.07, t −17, about 4 bp
against a 13 bp round trip), H17-style bounce, funding that pays 30-40 %/y but loses to momentum (H20). The edge is
not one more slow public signal. It is **forced flow (liquidations, funding-driven deleveraging) captured as a
liquidity provider at maker cost**, plus **letting H19 run forward in time** instead of spending more trials on it.

## Who pays and why it persists
* **Forced sellers and buyers.** A liquidation is a market order that ignores price. The H21 sign flip (more fuel above
  → price *lower*) is what you'd see if the volume map mostly tracks recent overshoot that then reverts. The reversal
  goes to whoever supplies liquidity after the forced flow. It lasts because leverage on Hyperliquid is retail and
  procyclical, and because the people who pay for it can't choose when they trade.
* **Leverage demand.** Longs pay funding: 51 % of hourly prints sit exactly at the 0.125 bp/h floor (about 11 %/y),
  and the tail runs from 2.6 bp/h (p99) to 14 bp/h (p99.9). That is a *risk premium* for capital and venue risk,
  not information. On its own it is not an edge (H1, H20).
* **Slow attention across coins** (H19): narratives spread from leaders to followers over 1-4 weeks. Placebo p is
  0.007 but there are only 3.5 years of data and subperiods −1.3 / 1.3 / 1.4. That is a sample-size problem, not a
  design problem.

## Data: what we have, what we need, what it costs
| Have | Gap |
|---|---|
| `hl_daily` 235 perps (58 delisted), `hl_funding_all` 133 perps hourly with premium (Jun 2023+) | No order book and no impact prices: true costs for alts are guessed |
| `binance_btc_1h` with `tbqv` (taker buy volume, never tested), OI from Sep 2020 | BTC only; no 1-minute bars |
| Live recorder (23 Dec+): `ctx` every 5 min, `hluniv` hourly, liquidations as they happen (`cflow`) | `ctx` keeps mark/funding/OI/volume but **drops `impactPxs`, `oraclePx`, `premium`** that HL already returns in the same call |

The cost problem is real. The coin ranked 30th by volume trades a median of **$4 M a day** (rank 10: $18 M, rank 60:
$1.5 M; last 18 months). The flat 2 bp slippage in `COSTS_BPS` is optimistic for half of the H19 universe.

**Needs (all free, engine work for the owner/organizer, not research):** (1) store `impactPxs`, `oraclePx` and
`premium` in `ctx` and `hluniv`; (2) `l2Book` top-10 levels every minute for the top 20 coins; (3) 1-minute candles for
the same coins, because a maker fill only counts if price trades *through* the limit. That means a few hundred MB a
month and nothing paid. Token-unlock calendars (Tokenomist, Messari) cost money, so they come later.

**Maker economics.** At the base tier HL charges 4.5 bp taker and 1.5 bp maker. Rebates (−0.1 to −0.3 bp) need a
0.5-3 % share of maker volume, which we will never reach. So the realistic floor is **about 3 bp round trip maker/maker,
or about 6-8 bp maker in / taker out**, against today's 13. That cut matters **only for signals where waiting is
natural**, i.e. contrarian ones. A momentum signal filled passively is filled mostly when it is wrong (adverse
selection). Lower costs therefore make H21-type reversal tradable in principle and leave H18/H19 almost unchanged
(H19 L14 costs 0.20/y against a 1.14/y gross; its problem is a vol of 70 %, not fees).

## Top 2 research directions

**D1 · Post-liquidation reversal, filled as a maker (needs about 6 months of recorder data, starting now).**
*Pre-register before looking:* for the top 20 HL perps, an event is an hour with recorded liquidation notional ≥ 5×
its trailing 30-day hourly median **and** an absolute return ≥ 2σ (trailing 30 days). At the event close, post a limit
order against the move at mid ∓ 0.5 × that hour's range. It counts as filled only if a later 1-minute low/high trades
through it within 60 minutes. Exit by taker at +6 h. Cost: 1.5 bp in, 4.5 bp plus measured impact out. Also run a
**control on day one**: the same rule triggered by the price move alone (no liquidation condition). The liquidation
data must add something over plain 1 h reversal, otherwise it is H17 again.
*Size needed:* a net mean of 10 bp or more per event over about 1,500 or more events. H21 suggests a gross of 4-15 bp
around such hours, so this is marginal by design.
*Kill:* at the 6-month look (one look, booked as one trial), if the net mean is under 5 bp, or t < 3, or the edge over
the price-only control is under 3 bp, close it for good. No re-parametrising.

**D2 · H19 forward in time, not across more variants.** Freeze `L14_reb1` today in `sokoresearch signals`
(hash-chained), with a liquidity filter set now: only coins whose recorded impact cost is ≤ 5 bp. Score it after 12
months against a cost-matched placebo. This adds **one** trial and buys time, which is the only thing H19 lacks.
*Size needed:* a net Sharpe of 0.5 or more forward, at a 70 % vol, after measured (not assumed) impact.
*Kill:* a forward Sharpe ≤ 0 at 12 months, or a measured impact that lifts costs above 0.5/y. Retire it then; no H19c.

Third tier, mentioned only: **listings and delistings.** There are 235 perps and only 8 new ones in all of 2026, so n is
too small for any gate. **Weekend effect:** mean funding is 0.097 vs 0.102 bp/h weekday vs weekend, so nothing is
there. **Binance 8 h funding-settlement flows** are cheap to test on `binance_btc_1h` but would almost surely come in
under cost.

## Biggest risk of my own proposal
D1 may just be **market making in disguise**. The reversal belongs to HFT liquidity providers with sub-second queue
priority. A 60-minute limit placed from a 5-minute recorder will fill on the events that keep going (the adverse
selection that the fill-through rule tries, imperfectly, to model) and miss the ones that snap back. A second risk is
that 6 months may hold no real cascade regime, so it reads like H19's short history again. That is why its kill
criterion is one-shot and strict.

## What the board should STOP doing
1. **Stop adding slow, public, daily crypto factors** (funding z, MVRV, stablecoins, trend variants). We have tested
   that family five times, and each new variant raises the DSR bar for everything else.
2. **Stop testing intraday ideas with an assumed 2 bp slippage.** Record impact prices first, then test.
3. **Stop counting a "strong t-stat but wrong sign" as a lead.** Flipping H21 after looking is snooping. The only
   honest follow-up is D1's pre-registered event study with a price-only control.
4. **Stop re-running near misses (H2, H19) on the same history.** Their only remaining test is forward time in the
   signal register.
