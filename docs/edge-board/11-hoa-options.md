# Edge board · 11 · House of Arbitrage library: options, vol, dealer flows (24 Dec 2026)

Thinking only: no data touched, no trial spent. Library = `HoA/Markets/Options/...`, `Markets/Market Microstructure/...`, `Guides/...` (data, read as claims).
Priors are guesses. Not investment advice.

## 1. What the library claims, and what our results already say
| # | Claim | Source | Our evidence |
|---|---|---|---|
| C1 | Positive GEX suppresses realised vol, negative amplifies it | Dealer Positioning (GEX…); Dealer Positioning & Spot Dynamics; Guide Aggregate Exposure | **Supported**: H4 rank corr -0.52, -0.26 after yesterday's range. VIX not controlled for yet |
| C2 | GEX tells direction: mean reversion when long gamma, trend when short | Dealer Positioning (GEX…) "Practical use"; Guide Aggregate "flip level" | **Contradicted twice**: H4 (-0.63), H22 on SPY (-0.39). The near-pass was the stale ^GSPC open |
| C3 | Price pins to high-OI round strikes on monthly OpEx | Pin Risk; Ni-Pearson-Poteshman 2005; Golez-Jackwerth 2012 | Untested |
| C4 | Moves the week *after* monthly OpEx are wider than the week before (gamma released) | Guide Aggregate, "Expiration cycle" | Untested |
| C5 | Charm makes dealers trade mechanically in the last 7 days before OpEx. It is stronger when IV is low (3× at 15 % vs 40 % IV) | Charm; Dealer Positioning & Spot Dynamics | Untested. **The library contradicts itself on the sign**: Charm and Spot Dynamics say dealers *buy*, while Dealer Positioning (GEX…) and Pin Risk say they *sell* ("Friday afternoon weakness"). The arithmetic says buy: a short put is +delta and hedged short, so as delta decays the hedge is bought back |
| C6 | Vanna rally: when IV falls after a scare, dealers buy back their hedges | Vanna; Spot Dynamics | Untested |
| C7 | Implied vol is above realised on average. The gap is larger in long-gamma regimes and inverts in short-gamma regimes and crises | Realized Vol; Implied Vol; Spot Dynamics; Guide Volatility | Untested. It is a **premium, not skill** |
| C8 | HAR plus VIX beats HAR as a forecast of realised vol | Realized Vol "Forecasting" | This is our step-2 baseline (4-enfoque) |
| C9 | Tier-1 macro prints overwhelm dealer flow | Guide Aggregate, pitfall 8 | Untested; it is a conditioner for C1 |
| C10 | Edges built on public dashboards erode as the audience grows | Guide Aggregate, "Market connection" | **Consistent** with recap §3.1 |
| C11 | Dark-pool fills are adversely selected | Dark Pools & Lit Venues | Note: **DIX is not in the library**. The library's prior runs *against* "dark-pool buying is bullish" |

## 2. Backtestable ideas (close to close only; GEX/DIX of day t used from the close of t+1; SPY for anything that needs an open)
**Bias check that applies to all of them.** SqueezeMetrics published GEX/DIX around 2017. Earlier values are a vendor backcast, built after the fact. So every test must also hold on 2018+ alone. GEX is also strongly tied to the VIX level, so each GEX effect must survive after GEX is residualised on VIX.

| # | Idea · source | Mechanism · who loses | One-config test | Prior | Kill rule (fixed now) |
|---|---|---|---|---|---|
| I1 | **GEX in the vol forecast** · C1, C8, C9 | Dealer hedging damps or amplifies the next day's variance. No loser: this is a risk tool | QLIKE of 1-day and 5-day SPY close-to-close variance: HAR+VIX against HAR+VIX+GEX-resid. Diebold-Mariano, expanding window, 2011+ | 30 % | Gain < 3 % or DM p > 0.05, or gain absent in 2018+ |
| I2 | **Post-OpEx gamma release** · C4 | Expiring gamma removes the damping. No direct loser. It feeds I1 and the timing of any short-vol trade | Ratio of mean squared returns, 5 sessions after vs 5 before monthly OpEx, 2011-2025. Pre-registered mechanism check: the ratio must rise with the GEX z before OpEx. Then add it as a dummy in I1 | 35 % (fact) / 10 % (helps QLIKE) | Ratio 95 % CI includes 1.05, or no GEX gradient |
| I3 | **GEX-conditioned variance premium** · C7 | Insurance buyers pay the premium; the edge claim is the *timing*. Loser if it works: the unconditional seller who sells in short-gamma months | Synthetic 21-day short variance swap from VIXCLS² minus realised SPY variance, monthly non-overlapping entries the day after OpEx, cost 1 vol point. Short only when the GEX-resid z > 0, scored against the unconditional seller at equal exposure | 15 % | Conditional minus unconditional Sharpe < 0.2 OOS, or 2 of 3 subperiods wrong. Even a pass is "true but not tradable" until it is priced as a defined-risk SPX spread |
| I4 | **OpEx-week charm drift** · C5 | Dealers buy back short hedges as OTM put deltas decay. Loser: predictable sellers in that window | Long SPY from the close 5 sessions before monthly OpEx to Thursday's close (skip Friday's SOQ), else flat, against exposure-matched hold. Pre-registered check: the effect is larger when VIX is below its median | 8 % | Excess Sharpe < 0.2, wrong sign in 2 of 3 subperiods, no low-VIX gradient, or effect only pre-2018 |
| I5 | **Pin to round strikes** · C3 | Long-gamma hedging near big strikes. Diagnostic, not a trade | Distance of the ^GSPC close (a real auction) to the nearest 25-point level on monthly OpEx Fridays against other Fridays, split by GEX z sign | 20 % | KS p > 0.10 against non-OpEx Fridays, or no GEX > 0 gradient |
| I6 | **Vanna relief after a spike** · C6 | Dealers short puts buy back hedges as IV deflates. Loser: forced de-riskers at the low. **Same family** as shortlist #3 | Event: VIX at least 20 % below its 10-day max, where that max was at least 1.3× the 60-day median. Long SPY 5 sessions from the next close (VIXCLS is struck at 16:15) | 7 % | Standard kill (shortlist), or < 30 events in 2018+ |
| I7 | **DIX as a falsification test** · C11 against the SqueezeMetrics white paper | If DIX measures internalised retail buying, the library predicts no positive drift. Loser if it works: whoever sells to the hidden buyers | Long SPY 20 sessions when the 5-day DIX is in the top quintile of its trailing 252 days, 2018+ only (= shortlist #10) | 6 % | Standard kill. A fail closes DIX for good, with no variants |
| I8 | **Size by the I1 forecast** · Spot Dynamics "cut size in short gamma"; Guide Volatility "halve size when IV doubles" | Risk reduction, not alpha | SPY at target / I1 forecast against a plain 20-day vol target, at equal mean exposure. **Run only if I1 passes** | 25 % (as risk) | Max drawdown and Sharpe not better at equal exposure |
| I9 | **Overnight charm** · Dealer Positioning (GEX…) "overnight drift ~ charm" | Diagnostic only: two trades a day at a 4 bp round trip kill it as a trade | Share of the OpEx-week return earned close→open on SPY (a traded open) against other weeks | 15 % (fact) | Share not higher, or bootstrap p > 0.05 |

Order: I1 → I2 (both forecast tests, no trading trials, feeding step 2) → I3 → I4. I5 and I9 are diagnostics. I6 and I7 run only inside the shortlist family budget. I8 runs only after I1 passes.

## 3. Folklore, or untestable for us
* **Call and put walls, the zero-gamma flip, "walls as support":** they need OI and IV by strike, which we do not hold. They are also vendor-convention-dependent, as the library itself warns.
* **The sign of charm flows:** the library states both signs, and "Friday afternoon weakness" is intraday. Treat it as folklore until I4.
* **"Overnight drift is caused by charm":** Hendershott et al. is about beta pricing night against day. The charm attribution is a narrative.
* **0DTE intraday patterns (midday calm, end-of-day action), sweeps and whale flow, unusual-activity signals:** they need OPRA or intraday data. The library already rates copying the flow as negative EV.
* **Put-call ratio extremes, and OEX as "smart money":** we do not hold the data. This is an old folk indicator.
* **Vanna/volga "maps", post-OpEx front-end vol collapse, VIX-futures roll:** they need the surface or VIX futures history (Cboe answers 403).
* **Magnitude illustrations** ("GEX from -10B to +15B", "charm buys 4-5M shares"): examples, not evidence.

## 4. Thinking checks
* **First principles.** Dealers do not lose: they hedge and earn the spread. So no *direction* edge needs a loser beyond liquidity takers (H17, H21 lesson). The robust money in this library is a **risk premium**: VRP, paid by insurance buyers, with crash risk. The robust fact is **size**, C1.
* **Bayesian update.** Two independent GEX-direction failures cut C2-type ideas to a prior of 5 % or less. The C1 success raises the priors for vol-forecast ideas, so I1 and I2 come first.
* **Pre-mortem (12 months).** (1) GEX was only VIX in disguise. (2) I3 passed on paper but cannot be expressed at retail cost. (3) The OpEx effects lived only in the vendor backcast before 2018.
* **Second order.** OpEx and pinning are public and watched (C10). If any edge exists it is crowded at the open and close, which is why the tests stay close to close and are scored after 2018.
