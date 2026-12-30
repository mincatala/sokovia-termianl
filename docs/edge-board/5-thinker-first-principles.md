# Edge board · 5 · Thinker 1 · First principles (+ second-order effects)

Thinking only: no data touched, no trial spent. Not investment advice.

## 0. The starting point (first principles)
Edge = someone systematically loses to you, accepts it for a reason, and nobody faster or cheaper has taken it.
The board asked *"which public signal has a stand-alone directional Sharpe?"*. That question can only find
**information** or **processing** edges, the two classes where Pau is weakest (same free data as everyone, slower
than every desk). 23 rejections are the expected answer to the wrong question, not proof that nothing exists.

Pau's real assets are the opposite of a fund's: **no benchmark, no redemptions, no career risk, tiny capacity
needs, years of patience, Spanish tax residency and Spanish/EU market access**. Edges should be looked for where
those traits matter and size, speed and data do not.

## 1. Taxonomy (score = Pau's comparative advantage 0-5)

| Source | Who loses | Why they accept it | Why fast/cheap players left it | Pau | Reason |
|---|---|---|---|---|---|
| Information (new facts first) | slower traders | they don't know | quants buy it first | **0** | free data, Spain, no access |
| Processing (better models of public data) | worse modellers | they can't | H3, H10-H16: consensus/markets already better | **1** | terminal is good, not better than the market |
| Behavioural (retail/emotional flows) | panic sellers, lottery buyers | psychology | mostly arbitraged in liquid markets (H14 calibrated) | **1** | only survives where capacity is tiny |
| Cost/speed | slow takers | — | HFT | **0** | 14 bp round trip vs 4 bp signal (H21) |
| Liquidity provision | impatient takers | immediacy is worth it | market makers own liquid books (H17, H21) | **1** | only as an *execution policy* (limit orders, never pay spread), not a strategy |
| Risk bearing (premia) | hedgers, insurers | they pay to shed risk | not alpha, it is a wage for pain | **3** | Pau can hold years and survive drawdowns funds can't; but it is beta, judge vs equal risk |
| **Structural: mandates** (index deletions, fallen angels, spin-off dumping, ratings rules) | index funds, IG-only mandates | rules force the trade on a known date | the effect is real but **small in capacity**: a €50m fund can't bother with a €20m-ADV small cap | **4** | no mandate, tiny size, can wait months for the rebound |
| **Structural: benchmark/career risk** (low-vol/BAB, deep value, holding through 3-year underperformance) | benchmarked managers | tracking error gets them fired | the constraint is the edge; it cannot be competed away by speed | **3** | no benchmark; but H8 failed on ETFs, so the implementation must differ |
| **Structural: calendar/tax flows** (month/quarter-end pension rebalancing, Dec loss harvesting, dividend-tax trades) | rebalancers, tax sellers | rules and fiscal year | partly arbitraged in large caps | **2** | known dates, cheap to test; liquid versions likely gone |
| **Event-driven with small capacity** (Spanish OPAs/tender offers, small merger arb, scrip-dividend rights, rights issues on BME) | sellers who want cash now, foreign funds that won't handle Spanish paperwork | time, complexity, local rules | deal sizes too small for arb funds; local language and procedures (CNMV) | **4** | Spanish resident, Spanish broker, patience; data is public (CNMV) but not packaged |
| **Tax/cost structure** (fund *traspasos* defer gains, loss harvesting, avoiding fees) | nobody, it's the State's timing | law | not a trade, so no one competes | **5** | certain, but it is after-tax return, not alpha; cannot pass the gate and needn't |
| Illiquidity premium (BME Growth, small EU caps, closed-end discounts) | holders who need liquidity | they can't wait | capacity | **3** | patient; but wide spreads, thin free data |

## 2. What the board ignored (the frame error)
1. **Everything was liquid, US-centric and directional.** Liquid + public + directional is exactly where the
   best-paid people compete. All 23 tests sat there.
2. **Constraint edges have a named loser and a date.** An index deletion, a downgrade to junk, a tender offer
   with a fixed price: the loser is forced, the trade is not a forecast. That changes the statistics too: fewer
   events, but each with a mechanism, so a pre-registered single rule (gate fix F-b) fits them.
3. **Capacity is a moat, not a flaw.** The board treated "too small for funds" as irrelevant. For Pau it is the
   main reason an edge can survive.
4. **True-but-not-tradable (H4, H21) was read as failure.** Second-order: it is useful as *execution and
   sizing* (when not to trade, when to post limits), which lowers the cost of whatever else he does.

## 3. Second-order effects
* If a capacity-limited edge works, nobody big reacts: it stays small, which is fine at Pau's size.
  Kill risk is crowding by other retail (forums), not by funds.
* Mandate edges shrink when they become famous (S&P inclusion effect fell from ~7 % to ~1 % after 2000).
  Expect the documented size to be an upper bound; look where the literature is thin (EU/Spain, small indices).
* Event-driven risk is **lumpy**: one broken deal can erase ten wins. That is risk bearing in disguise, so it must
  be judged with tail losses written next to the Sharpe, like D in `4-enfoque.md`.
* Bias check: the terminal is sunk cost. These edges need almost none of it (CNMV filings, index calendars).
  The terminal's value is as context and risk tool, not as the edge.

## 4. Three most promising sources, one pre-registrable question each (do not test yet)
1. **Spanish tender offers / small merger arbitrage (score 4).**
   *Q:* Across every CNMV-authorised OPA 2005-2025 with a cash offer, does buying the day after authorisation at the
   close and tendering (or exiting at completion/failure) earn an annualised return above the Letras 12-month yield
   by ≥ 3 pp net of 0.2 % costs, with deal failures included? Kill if the excess is < 1 pp or one failure takes
   > 40 % of total gains.
2. **Forced sellers in small European caps (score 4).**
   *Q:* For stocks deleted from IBEX 35, IBEX Medium Cap and STOXX Europe 600 (announcement known in advance),
   is the 60-trading-day return from the effective date minus the sector ETF > 0 with p ≤ 0.05, net of 0.5 %
   round trip, and larger in the bottom liquidity tercile? Kill if the mean is ≤ 0 or the effect is only in the top tercile.
3. **Scrip-dividend and rights-issue mechanics on BME (score 4, Spanish-specific).**
   *Q:* In Spanish *dividendo flexible* and rights issues 2010-2025, does the traded right deviate from its
   theoretical value (issuer's fixed purchase price or share-derived value) by more than its bid-ask plus 0.1 %
   on ≥ 20 % of trading days, in a direction an investor could capture by choosing cash/shares/sell? Kill if the
   deviation is inside the spread on ≥ 80 % of days.

Free data caveat: none of these is in `research-hist/`. CNMV filings and BME notices are public; index
deletion lists exist in press releases. Building them is manual work, not a trial. A Spanish broker and
Spanish tax treatment must be confirmed by Pau before any of this matters.

Not investment advice.
