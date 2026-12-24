# Edge board · 11 · House of Arbitrage library: macro, policy and rates (24 Dec 2026)

This is thinking only: no data was touched and no trial was spent. Sources: `mac/` (Expectations, Fiscal and Monetary Policy,
Medium Run, Measuring the Economy, IS-LM Extended) and `opt/` (Monetary Policy & Central Banks [MPCB], Inflation & Interest Rate
Dynamics [IIR], Macro Indicators & Data Releases [MIDR], Business Cycles [BC], Global Macro Frameworks [GMF], The Yield
Curve [YC], Repo, Credit Spreads [CS], Economic Calendar Playbook [ECP], Understanding Data [UD]). Every prior is a guess. Not investment advice.

**Data fact check first.** `fred_daily` holds only DGS2, DGS10, the broad dollar and 6 FX pairs. `fred_weekly` holds ICSA, CCSA,
DFF, gasoline and ADP. **We hold no breakevens, TIPS yields, credit spreads, SOFR, IORB or 3-month bills.** The proxies we do hold
are TIP−IEF (breakeven), HYG/LQD−IEF (credit) and SHY. Everything else is one free FRED download (DFII10, T5YIE, T5YIFR, DGS3MO,
SOFR, IORB, BAA10Y). The ICE BofA OAS series on FRED may only cover recent years; check before relying on them.

## 1. Testable claims in the library, against our results
| Claim (file) | Our evidence |
|---|---|
| Prices react to the surprise vs consensus, not the level (Measuring; MIDR) | **Supported**: release-day 2y corr 0.21 (H3) |
| Surprises "propagate over hours and days"; post-announcement drift is retail's opening (ECP, last section) | **Contradicted** at day+ horizon: H3 OOS −0.20. Hours untested (no intraday history) |
| OIS/fed funds futures are the best policy-path gauge (MPCB best practice 3) | **Supported**: H15, futures beat Polymarket |
| Expectations hypothesis rejected, forwards include a term premium (YC; Expectations) | Consistent with the "futures over-price hikes = premium" trap (`8-us-sintesis.md`) |
| Inversion precedes every recession, 6-24 m lead (BC; YC; Medium Run) | **Contradicted OOS**: v49 term-spread logits lost to the base rate 1999-2025. The library itself admits the 2022-24 miss |
| Consensus errors are systematic, NFP under-predicted in expansions (MIDR pitfall 8) | Weak hint: H10 payrolls made money, H16 did not replicate. No consensus history to test it |
| Surprise indices mean-revert as consensus catches up (Measuring; MIDR) | Untested; not tradable without consensus history |
| Revisions are large near turning points; use vintages (Measuring; UD) | Supported as method (H10; CFNAI caveat on the A model) |
| "Retail edge is process, not access" (UD) | **Contradicted for us**: H10 had vintage discipline and still lost to the market |
| Short-horizon expectations up with stable 5y5y = supply shock; both up = de-anchoring, front end reprices hardest (Medium Run, desk) | Untested, no breakevens stored |
| Credit leads equities by 3-6 m; spreads mean-revert after blowouts (CS) | Untested. The mean reversion is a premium (cf. H6) |
| Stock-bond correlation turns positive in inflation regimes (GMF) | Untested; shortlist #11 already uses it |
| A market path far from the Taylor-rule range is a front-end screen (Medium Run, policy rules desk) | Untested |
| Funding wedges widening while the central bank cuts → risk assets fall further (IS-LM desk); SOFR−IORB flags reserve scarcity (MPCB; Repo) | Untested |
| Event vol is fairly priced or rich (ECP) | Consistent with the variance premium; we hold no options data |

## 2. Backtestable ideas (one config each, fixed before data)
Board rule (`4-enfoque.md`): directional signals from public, slow data have failed 23 times. So ideas 1-3 are **size features** for
the board's QLIKE vol test and spend no trading trial. Ideas 4-9 are directional and do spend trials. Register at most two of them.

| # | Idea · library | Mechanism · who loses | One config (data) | Prior | Kill |
|---|---|---|---|---|---|
| 1 | **Funding wedge → equity vol** · IS-LM desk, Repo (Sep 2019), MPCB | Not alpha: funding stress shows before balance sheets de-risk | Feature: SOFR−IORB (IOER before 2021), 5-day max, **quarter/month-end days excluded**, added to HAR+VIX for 20-day SPY vol (one download, 2018+) | 15 % as feature | QLIKE gain < 1 % or DM p > 0.10 |
| 2 | **Curve regime → vol** · YC (bull/bear steepener), BC | Bear steepener (term premium, fiscal) and bull steepener (cuts priced) are the stress states | Feature: 4 states from the signs of 20-day Δ2y and Δ(10y−2y) (DGS2/DGS10, 1976+) | 15 % | as 1 |
| 3 | **"Good news is bad news" regime → release-day size** · Expectations (stock prices and macro) | When the market fears tightening, data days move stocks more | Feature: sign of rolling 60-day SPY/IEF return correlation × release-day dummy | 12 % | as 1 |
| 4 | **Path surprise after FOMC** · Expectations (a persistent surprise moves the 2y twice as much as a temporary one), MPCB desk | Bond funds rebalance slowly after a change in the *path*, not the target | Path = Δ2y − Δ3m bill on the FOMC day (DGS3MO download, ~220 meetings 1999+); follow its sign in 2y futures for 20 days. **Child of shortlist #12/H3, not a new id.** ZQ (2023+, ~28 meetings) only as a check | 4 % | hit ≤ 55 %, a subperiod ≤ 0, or the sign needs 2008 |
| 5 | **Claims trigger → defensives** · Medium Run desk (claims + new orders + HY spreads), BC | Benchmarked equity managers rotate late (career risk) | 4-week ICSA up > 15 % over 13 weeks → long XLU+XLP / short XLY+XLI for 60 days, 1999+. ICSA is today's vintage: flag the look-ahead | 5 % | OOS net < 0.2 or fewer than 12 episodes |
| 6 | **Credit-equity divergence** · CS (credit leads 3-6 m), IS-LM wedge | Equity holders slower than credit desks. **Red team:** HYG trades on stale bond prices and lags stocks day to day, so in ETFs the lead may run the other way. The real lead lives in CDX, which we lack | HYG−IEF 20-day excess < −1σ while SPY 20-day ≥ 0 → SPY flat for 20 days, else long; vs exposure-matched hold, 2008+ | 4 % | as 5, or the effect is only in 2008 |
| 7 | **De-anchoring → front end** · Medium Run (desk), MPCB pitfall 3 | Front-end holders anchored on guidance; the Fed smooths (ρ ≈ 0.8) and moves late | T5YIE and T5YIFR both up > 1σ in 20 days → short 2y futures for 60 days (download, 2003+) | 3 % | fewer than 8 episodes, or 2021-22 alone carries it |
| 8 | **Taylor gap** · Medium Run (policy rules), MPCB | Same loser as 7. **Red team:** forwards already price the inertia | 2y vs the Taylor-1993 range from ALFRED core CPI and the unemployment gap; 2y > 150 bp below the range → short 2y for 3 months | 2 % | sign flips when any one cycle is dropped |
| 9 | **Real-rate shock → gold** · IIR (real vs breakeven split, gold) | Gold slow to absorb a large real-yield move | 5-day Δ real yield (IEF−TIP proxy) > 1σ → short GLD for 10 days, 2004+ | 2 % | dead if 2022-25 (gold up with real yields) has the wrong sign |

Not a trade: **revision patterns**. Whether claims predict the 2-month payroll revision (ALFRED) belongs in TRIANGLE as product value, as `7-us-macro-info.md` already said.

## 3. Textbook-true, not tradable for us
* Inversion → recession: about 8 events, and it already lost OOS to the base rate (v49).
* QE lowered the 10y by 50-100 bp; Jackson Hole; statement-then-presser reversal; "fade the first minute": announcement or intraday effects that faster desks take. Our recorder only started on 23 Dec 2026.
* Rich event vol, a collectable inflation risk premium, buying credit after blowouts: these are **risk premia** and crash puts, and we hold no options or swaps.
* The four-quadrant asset map and cycle rotation: the library itself says calling the phase in real time is "the hard part".
* r−g debt arithmetic, fiscal dominance, Phillips-curve anchoring: true over years, with one or two episodes each, and priced in term premia and breakevens.
* "A first cut is good for stocks unless it is recession-driven": about 6 cycles.

## 4. Bias check and pre-mortem
The library is consensus textbook knowledge. Anything written in it is public by definition, so my prior that any single claim is a
net edge is ≤ 5 %. Its own "retail edge = process" line is the one claim we have already falsified.
Pre-mortem (12 months on, the plan failed): (1) we tested 6-9 as nine new ids and spent the DSR budget; (2) one passed on the 2008 or
2022 episode alone; (3) a feature "improved vol" only through noise correlated with VIX. Guard: features 1-3 go in one QLIKE test,
at most ideas 4 and 5 become trading trials, and the kill rules above are fixed now.
