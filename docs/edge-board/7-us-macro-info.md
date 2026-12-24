# Edge board · 7 · Thinker: outside view + inversion on US macro information

24 Dec 2026. Thinking only: no data touched, no trial spent. [L] = literature from memory, not rechecked. [G] = guess. Not investment advice.
Note: Pau's line "no me gusta mercado americano i macro hay que pensar" can be read two ways ("I don't like" vs "No, I like"). This paper follows the brief (US macro). Pau should confirm which he meant.

## 1. The outside view first
* **What we already learned, with large N:** consensus and Polymarket beat our release models (H10/H11). Futures beat Polymarket on the Fed (H15). The 2y reprices inside the release day (H3). I read these as likelihood ratios of about 0.2 each [G] against "we know more than the market about the *next print*". That question is closed.
* **What was never tested:** horizons of **months**, where Pau's real advantages count (no benchmark, no career risk, patience).
* **The catch (inversion).** Month-horizon macro edges live at **turning points**. Since 1999 there are about 3 recessions and 4-5 easing cycles. No gate can validate an N of 5, and anything that "passes" on 5 events is curve fitting. Most month-horizon "mispricings" are also **risk premia**: someone is paid to carry the risk, and nobody is making an error.
* **Prior** that a single retail researcher has a month-horizon macro information edge, net and usable: **3-5 % [G]**. Prior that a related *premium* exists: **60-70 % [G]**.

## 2. The six candidates
| Idea | Who would lose, and why | Prior (alpha) [G] | Test with our data (recap §4) | How Pau could express it from Spain |
|---|---|---|---|---|
| **Fed path vs futures, 6-12 m** | Hedgers who overpay for insurance against hikes. Futures over-predicted rates in easing cycles and under-predicted them in 2022 [L: Piazzesi-Swanson 2008, excess returns are predictable]. That is a **term premium**, not an error. Edge exists only if our regime or recession model predicts the *conditional* error beyond the premium. | 4 % | Partly. DFF, DTB6/DGS1 and Kim-Wright give a forward-vs-realised error since 1999. `zq_daily` covers 2023+ only. About 4 cycles. | SOFR futures (CME) or a short-duration US Treasury UCITS ETF |
| **Regime turns (HMM, recession A model)** | Benchmarked holders who cannot step aside early. But the A model beats the **base rate**, not credit spreads or the curve. | 3 % | Diagnostic only: 3 recessions, and 2020 was exogenous | Duration via UCITS ETF or futures |
| **Revisions (ALFRED, QCEW benchmark)** | Nobody, really. QCEW and the Philly Fed early benchmarks are public months ahead. The Aug 2024 −818k benchmark barely moved markets because it was already known. A processing edge, with about 20 benchmark events. | 2 % | Yes for *predicting revisions*. No for *trading them*, because there is no consensus history to measure surprise. | None. Use it in TRIANGLE (target the final print), which is product value |
| **Cross-market gaps** (breakevens vs CPI swaps vs PM vs dots) | No one at our scale. The TIPS-swap basis is a liquidity and balance-sheet premium that needs repo [L: Fleckenstein-Longstaff-Lustig 2014]. Dots are known to be biased and the market discounts them correctly. PM vs futures was already tested (H15). | 1 % | Not executable | **Kill without a trial** |
| **Drift after FOMC over weeks** | Slow real-money flows (bond funds) rebalancing after policy news. Post-FOMC drift in bond yields has been reported [L: Brooks-Katz-Lustig, from memory]. This is *not* H3, which tested data releases over 1-5 days. | 5 % (2 % net) | **Yes, and cleanly.** About 220 meetings since 1999. Use the FOMC-day 2y change as a *market-based* surprise, so no consensus history is needed. | 2y/10y Treasury futures or UCITS Treasury ETFs. Each ETF round trip is taxable in Spain. |
| **Asymmetric options when our recession probability is far above "the market's"** | Option sellers, but only if our timing beats the **variance risk premium**. On average, buying puts is the losing side [L]. There is no observable "market-implied recession probability" to compare against. | 2-3 % | **No.** We hold no options history. | Options on SOFR or Treasury futures. PRIIPs blocks US-listed ETF options for EU retail. |

## 3. Inversion: how we would guarantee failure here
1. **Harvest a premium and call it skill.** Receiving rates whenever recession odds rise earns the term premium plus the flight-to-quality hedge payoff, and it loses everything in a 2022. Being short equities on a "regime shift" pays away the equity premium. Buying puts pays away the variance risk premium. The equity "announcement premium" and the pre-FOMC drift [L: Savor-Wilson; Lucca-Moench, which faded after publication] are premia or crowded anomalies too.
2. **Validate on 4 cycles.** Drop one cycle at a time. If the sign flips, it is an anecdote.
3. **Use revised data.** CFNAI and payrolls are revised. A recession signal built on final data is look-ahead, so always use ALFRED vintages.
4. **Add variants under new ids.** Any FOMC-drift test is a child of H3 for the DSR count.
5. **Mistake "true" for "tradable".** A forecast edge of 3 bp a month on the 2y is worth nothing after ETF spreads and Spanish tax.

## 4. Bayesian update and what would move me
* Short horizon: closed (see §1).
* Month horizon: untouched, so the prior stays at 3-5 %.
* **FOMC drift:** one clean test that shows it (hit rate ≥ 58 %, net of costs, both halves positive) → 15 %. A null → 1 %, and the US macro-information line closes.
* **Fed-path conditional bias:** recession probability adds out-of-sample R² > 0 beyond Kim-Wright in at least 3 of 4 cycles → 10 %, still a premium-timing story.

## 5. Three questions to pre-register (TOML fixed before touching data)
1. **Post-FOMC drift (parent id H3, one config).** Sign of the 2y change on the FOMC day (scheduled meetings 1999-2026) predicts the 2y change from day +1 to day +20. Cost: 1 bp round trip.
   **Kill:** hit rate ≤ 55 %, *or* net mean ≤ 0, *or* bootstrap p > 0.05, *or* one of three subperiods ≤ 0, *or* the result holds only with 2008 included.
2. **Fed-path conditional bias (diagnostic, one registry trial, no trading rule).** Does the point-in-time recession probability predict the error of the 6-month-ahead fed funds rate implied by bills beyond the Kim-Wright premium? Use expanding windows.
   **Kill:** OOS R² ≤ 0 against a premium-only model, *or* the sign flips when any single easing cycle is dropped. If it fails, the A model stays an input to the terminal and never becomes a trade.
3. **Pau's month-horizon judgement log.** About 3 frozen probabilities a week on variables 3-12 months out (number of cuts by a date, core PCE above a level, NBER start), scored by Brier against the SOFR-futures or Polymarket price at the same timestamp.
   **Kill:** after 40 resolved calls, Brier skill ≤ 0 or its 90 % interval includes 0. Hard stop on 30 June 2027 under the board rule. Of the three, this is the one that tests the only edge a macro thinker could still have: judgement at turning points.

**Kill without a trial:** cross-market gaps, revision trading and options timing (no data, or not executable for Pau).
