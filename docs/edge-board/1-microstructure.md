# Edge board · 1 · Microstructure & liquidity provision

Seat: market making, spread capture, funding/basis, forced flow. 24 Dec 2026. Not investment advice.

## Thesis
After 221 trials, the one pattern that keeps coming back is that **the money sits with whoever supplies immediacy or leverage, not with whoever predicts**.
H17 (the Polymarket bounce goes to the maker), H21 (a reversal after forced flow, t −17 but 4 bp < 14 bp) and H20 (funding pays 30-40 %/y) all point there.
So we should stop searching for direction and study the two sides that get paid: **leverage supply (basis and funding)** and **patient liquidity after forced flow**.

## Who pays and why it persists
* **Leveraged longs pay funding.** Retail wants leverage without margin loans, and on-venue capital to take the other side is limited by venue risk.
  Descriptive check (no returns computed): BTC funding on Hyperliquid averaged about **14 %/y** since Jun 2023 (median 0.125 bp/h, which is the venue's 0.01 %/8 h interest term), against roughly **7 %/y** on Binance over the same span.
  Absolute premium: median 4 bp, p95 10 bp. The gap is structural (HL formula and user base), not a forecast.
* **Liquidated and impatient traders pay the spread.** Liquidations are market orders that must trade now.
  H21's IC of −0.05 to −0.07 at 1 h is the price concession they leave behind, and liquidity providers collect it.
  It persists because providing liquidity into a cascade needs capital that won't panic, not speed alone.
* We cannot be the fast market maker (Windows PC, roughly 150 ms or more to the HL API, no co-location).
  We can be **slow capital**: carry held for weeks, or resting orders held for minutes to hours.

## What data we have / need (and cost)
| Need | Have | Gap · cost |
|---|---|---|
| Funding + premium, 133 HL perps hourly | `hl_funding_all` 2023-06 → now | — |
| Binance BTC funding 8 h, OI, taker volume | `binance_btc_1h`/`_oi` 2020 → now | ETH/SOL funding: free API, run on PC (451 from the cloud) |
| Spot BTC/ETH reference | coinmetrics daily, HL daily | HL spot / Binance spot 1 h: free |
| Liquidations | recorder `cflow` since 23 Dec | days only, so it can only be tested going forward |
| **Order book + raw tape** | **none** (the recorder keeps only big blocks and liquidations) | Add HL `l2Book` (top 20 levels, 1 s) and `trades` for BTC/ETH/SOL: free websocket, about 10-30 MB/day gz |
| ADL / venue-stress events | none | HL `userFills`/announcements for Mar 2025 (JELLY) and 10 Oct 2025 (ADL): manual, free |
| HLP vault P&L (the house's own book) | none | HL `vaultDetails` portfolio history: free. A benchmark for what "being the maker" earned |

Total cost: €0. The real cost is **calendar time**, because microstructure data cannot be backfilled for free.

## Direction 1: delta-neutral funding carry on BTC (leverage supply)
**Pre-registrable H-MS1.** Hold short HL BTC perp against long BTC spot (or long Binance perp), at equal notional and 1x per leg.
Rebalance only when the hedge drifts by more than 5 %. Funding is received hourly, costs are charged on 4 legs, and margin sits idle.
The test: this earns more than €STR/T-bill cash, net, out of sample.
**One configuration, no grid**, to protect the DSR. The benchmark is cash, not buy-and-hold BTC (this is carry, not timing).
* Expected size: about 14 %/y gross, minus roughly 7 % if the hedge is a Binance perp, minus about 0.5 %/y in costs, minus 2-4 % opportunity cost.
  That leaves something like **3-8 %/y over cash** on notional, with very low day-to-day volatility.
* Kill if any of these holds:
  * OOS carry over cash is below 3 %/y.
  * Funding is negative on more than 30 % of weeks in any subperiod.
  * A replay of the Oct 2025 ADL day (hedge leg force-closed) shows a loss larger than one year of carry.
* What it is: a **risk premium, not alpha**. The gate will grant it a flattering Sharpe, so the report must show the tail stress next to the Sharpe.

## Direction 2: patient liquidity after liquidation bursts (spread capture)
**Pre-registrable H-MS2 (forward-only, from the recorder).** The trigger is HL liquidation notional for BTC or ETH within 1 min above the trailing 30-day p99.
On a trigger, rest a limit order on the opposite side, 10 bp behind the mid at trigger time, live for 5 min. Count it filled only if the recorded tape prints *through* the price (conservative on queue position).
Exit with a taker order after 30 min. The test: mean markout net of the maker fee (1.5 bp) plus the taker exit (4.5 bp) plus 2 bp of slippage is above zero.
* Expected size: H21 implies a 1 h concession of a few bp on average, much larger in the tail where the trigger sits.
  It must clear **about 8 bp per round trip**; a taker needs 14.
* Kill:
  * After 60 filled events or 10 weeks, the mean net markout is ≤ 0, or
  * the 5-min markout of fills is negative with t < −2 (adverse selection: we are filled only when we are wrong).
* Precondition: add `l2Book` and raw `trades` to `REC_T` first. Without them the fill simulation is fiction.
* Cross-check: HLP's history shows whether the house actually earned liquidation flow net of its blow-ups. If HLP did not, a slower copy of it won't.

## Biggest risk of my own proposal
* **D1 is selling a crash put**: venue failure, ADL closing the hedge at the worst moment, stablecoin depeg. Years of 5 % can go in a day, and a short sample (2023+) has not priced that in.
* **D2 suffers from simulated-fill optimism.** We are the slowest participant, and a fill-through rule still ignores who sits ahead of us. The live sample will be small.
* Both may be **inaccessible to the owner**: whether EU/Spanish retail can use HL or Binance derivatives, and the tax treatment of hourly funding, have to be checked before any research time is spent. That is a legal question, not a research one.

## What the board should STOP doing
1. Testing **slow public signals on daily bars** (trend, carry, momentum, positioning variants): five families are dead, and every variant raises the bar for the next one.
2. **Re-gridding near misses** (H7, H2, H19). Most of their placebo and subperiod gains are already spent.
3. Building **taker strategies with horizons under one day**. At 14 bp round trip, our IC levels (≤ 0.07) cannot pay. Either a maker leg or nothing.
4. Running **Polymarket backtests on last-trade prices** (H13 was an artefact). Books or nothing.
5. Using **grids larger than 1-2 configurations** per hypothesis. From here on, a hypothesis should be one pre-written rule with one benchmark chosen in advance.
