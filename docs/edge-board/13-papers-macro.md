# 13 · What macro/rates desks actually use: rules from nine sell-side papers

Read-only pass over nine papers in the shared "Papers" Drive folder (Oct–Dec 2026). The goal was the **frameworks**, not the current views. In short: most of what is in these papers is views wrapped in a framework. Only four rules can be stated precisely, and three of them can be tested on free US daily data. No paper shows an out-of-sample record for its own rule.

## 1. Frameworks, paper by paper

**«Drivers of G4 Term Premium» (GS Global Markets Analyst, 16 Oct).**
- **What it is:** a monthly G4 panel regression of 10y term premium (average of GS and Kim-Wright) on five inputs:
  - long-run inflation expectations (Consensus 6–10y);
  - policy-rate uncertainty (dispersion of 1y-ahead short-rate forecasts);
  - unemployment;
  - central-bank holdings as % of GDP;
  - debt stock × long-rate survey ("fiscal pressure").
- **Evidence:** it explains 70–80 % of the +150–200 bp since 2021. QT added 25–55 bp and fiscal pressure 20–70 bp. The residual is 35–50 bp. The stock-bond correlation rises when policy shocks are more volatile than growth shocks.
- **Rule?** Not really. It is a fair-value model with no stated horizon for mean reversion, and it is fitted in-sample. It says "limited room to decline while uncertainty stays high", which is a view.
- **Replicable?** Partly. Kim-Wright is on FRED as `THREEFYTP10` and ACM is on the NY Fed site. Fed holdings/GDP and debt/GDP (`GFDEGDQ188S`) are free. Consensus Economics is not free; the proxy is the Philly Fed SPF dispersion, which is quarterly.

**«GS Rates MarketStrats: Are higher yields beginning to cause cracks?» (16 Oct).**
- **Framework:** yields rise until they produce stress at the weakest issuers. The examples are high-debt sovereigns (OAT) and sub-IG AI borrowers (CoreWeave spread +500 bp). Markets "struggle to hold terminal at clearly restrictive levels".
- **Rule?** No. It is a narrative and a trade preference (receive 2y2y). It does give a testable mechanism: stress shows first in the lowest-quality credit.

**«Risk Premium in Pictures: Why have higher bond yields not derailed the equity rally?» (SG, 30 Sep).**
- **Rule:** US ERP (cost of equity from SG's own internal-rate-of-return model, minus the 10y yield) below 3 % is the "danger zone".
- **Evidence:** ERP was below 3 % less than 10 % of the time since 1990. After sub-3 % readings, US equities were flat over the next 12 months and underperformed USTs. They also give a 10y level of 6 % as the point where equities need 2027–28 EPS upgrades to hold ERP at 3 %.
- **Caveats:** this is in-sample, with roughly 3 independent episodes (dot-com, 2007, 2024–26). The cost of equity uses SG's own earnings forecasts.

**«MS Cross-Asset Strategy: Impact of Higher Yields on Growth and Equities» (24 Sep).**
- **Macro sensitivity (FRB/US simulation):** +100 bp of term premium costs −1.5 to −2.0 pp of GDP over 8 quarters and +0.7 to 1.0 pp of unemployment.
- **Equity rule:** the *driver* matters. When yields rise on growth (real yields) or on inflation expectations, ERP stays compressed and multiples hold. Since 2001, 10y yields above 5 % have coincided with ERP that was on average negative. When yields rise on term premium, the cushion breaks and they cite a 5–10 % pullback risk.
- **Caveats:** monthly buckets since 2001 with ±1 SD bars, no forward returns and no OOS test. The term-premium split is asserted, not tested.
- **Replicable?** This is the most useful paper for us. All three parts of the split are free daily:
  - real yield: `DFII10`;
  - inflation compensation: `T10YIE` / `T5YIE`;
  - term premium: ACM or `THREEFYTP10`.

**«Global Rates Trader: Risk Off Inflation» (GS, 16 Oct).**
- **Rules disclosed:**
  1. Bond-fund positioning underweight (FPI around −0.5 to −0.75σ) is "typically consistent with lower yields over subsequent quarters". The indicator is proprietary.
  2. The 3-month bond/equity correlation by regime decides whether duration hedges equities. They show three regimes: 2018–21, 2021–Mar 26 and Apr 26–now.
  3. CFTC TFF positioning is duration-weighted by investor type.
- **Our record:** H6 (CFTC contrarian) already failed. The correlation idea overlaps shortlist #11.

**«GS Credit MarketStrats: HY vs IG divergence» (11 Oct, EUR).**
- **Rule:** technicals = net issuance − fund flows. A bad HY technical with an improving IG technical means HY/IG decompression. Dispersion in the widest names leads, and "the BBs catch up wider" later. Risk assets need rate *stabilisation* (5y realised vol under 3 bp/day) more than a rally.
- **Data:** flows are Lipper (not free) and EUR. The US analogue on FRED is the CCC−BB OAS gap and realised vol of `DGS5`.

**«Hedge Fund Strategy Outlook Q4 2026» (K2 / Franklin Templeton).**
- **What it is:** buckets with z-score convictions. Examples: L/S tech +1.4, fixed-income RV +0.9, merger arb −0.6, systematic macro −0.9, direct lending −3.0.
- **Stated drivers:**
  - single-stock dispersion (DSPX) vs index vol (VIX) for equity market neutral;
  - merger spreads held tight by multi-PM capital despite record M&A;
  - central-bank dispersion for fixed-income arbitrage;
  - systematic vol selling holding index vol down;
  - in credit, CCC spreads widening YTD while IG/BB are flat.
- **Missing:** no return attribution and no history of the scores, so it is an allocator opinion. The CCC/BB bifurcation is the only usable observation.

**«Citi Global Macro Trade Ideas Radar» (20 Oct) and «Citi US Rates: SOFR bear flattener to outright short» (15 Dec).**
- **Entry/stop/target protocol:**
  - every idea has an entry, a target and a stop ("watch level");
  - risk is 0.25–1 % of the model portfolio per idea, normalised by 5y historical VaR;
  - inclusion needs liquidity (≥100k DV01 DM) and risk/reward ≥ ~1.5:1;
  - option structures (1x2 put spreads, CMS cap ladders, conditional curve trades) are used to buy cheap convexity;
  - stops are honoured ("we take our trailing stop seriously").
- **Their own closed book (unique trades, Jul 25–Sep 26):** about 13 wins and 15 losses. Most losses come from exogenous shocks (the Iran war, a hawkish Fed). The edge they claim is payoff asymmetry plus discipline, not hit rate.
- **Takeaway:** this is an *execution* framework to wrap around a validated signal. It is not a source of edge.

## 2. Critical sort

| Item | Type | Free data? | Verdict |
|---|---|---|---|
| Term-premium fair value (GS) | In-sample model, no horizon | Partial (SPF quarterly) | Low power; test only as residual z |
| ERP < 3 % (SG) | In-sample, ~3 episodes | Shiller EY (monthly) | Too few events; diagnostic only |
| Driver split of yield rise (MS) | Asserted relation | Yes, daily | **Test** |
| Positioning contrarian (GS) | Proprietary | CFTC TFF | Same family as H6; skip |
| HY/IG technicals (GS credit) | EUR flows | US proxy only | **Test the CCC−BB variant** |
| Rates-vol stabilisation → credit | Desk heuristic | Yes | **Test** |
| Stock-bond correlation regime | Well documented in academia | Yes | Already shortlist #11 |
| HF buckets (K2) | Opinion scores | No | Context only |
| Trade-idea protocol (Citi) | Process | n/a | Adopt for execution |

## 3. Pre-registrable US hypotheses (one configuration each)

Common settings:
- **Cost:** 2 bp per ETF switch (5 bp for HYG).
- **Gate:** walk-forward from 2006, DSR over the full registry, one-shot holdout 2023-07 → 2026-12, BH-FDR in this family of three.
- **Look-ahead:** signals use the t−1 close and FRED values as published. ACM is end-of-day and Kim-Wright lags. Use real-time ACM and `DFII10`/`T10YIE` as of t−1.

**P-M1 · Term-premium-led yield shock → equity underweight (from MS, SG and «cracks»).**
- **Signal:** the 20-day Δ`DGS10` is above +2σ of its own trailing 3-year distribution of 20-day changes, *and* the 20-day ΔACM TP10 explains at least 50 % of it.
- **Position:** 50 % SPY / 50 % SHY for 20 trading days, otherwise 100 % SPY.
- **Placebo:** the same trigger driven by `DFII10` with TP under 50 % (the "growth" shock). MS predicts no effect there.
- **Kill:** OOS Sharpe gain over SPY ≤ 0, *or* the TP-led and growth-led triggers show no difference (bootstrap p > 0.10), *or* fewer than 15 independent triggers OOS. If too few events, report it as a diagnostic and stop.

**P-M2 · CCC−BB bifurcation → HY underperforms IG (from K2 and the GS credit paper).**
- **Signal:** 63-day Δ(`BAMLH0A3HYC` − `BAMLH0A1HYBB`) > +1σ (trailing 3y) while 63-day Δ`BAMLH0A0HYM2` < +0.5σ. In words: the low end is cracking while the index is calm.
- **Position:** short HYG / long LQD, duration-matched with IEF, for 63 days. Otherwise flat.
- **Data check first:** FRED may serve only recent history for ICE BofA series. If fewer than 15 years are available, use Moody's `BAA10Y`/`AAA10Y` as a proxy and register that version only.
- **Kill:** OOS net Sharpe < 0.3, or DSR < 0.95, or the edge disappears when 2008 and 2020 are excluded.

**P-M3 · Rates-vol stabilisation → long credit (from the GS credit paper).**
- **Signal:** 10-day realised vol of Δ`DGS5` was above its 1y 90th percentile within the last 30 days and now sits below its 1y median.
- **Position:** long HYG vs IEF (duration-hedged) for 20 days. Otherwise flat.
- **Kill:** OOS net Sharpe < 0.3, or bootstrap p > 0.05, or results that only match generic vol-of-rates mean reversion (placebo: the same rule with a random 30-day offset).

P-M4 (term-premium residual z → TLT vs SHY, quarterly) is **not** registered. It would have about 25 independent quarters OOS and an input (SPF dispersion) that is revised in practice, which is too little power to pass DSR.

## 4. Honest priors

- **P-M1:** about 20–25 %. The trigger is rare, and the MS split is plausible but unproven. Its main value may be risk control, not return.
- **P-M2:** about 15 %. Credit-quality spread momentum is known and partly arbitraged. HYG trading costs and the tracking gap to the OAS index bite.
- **P-M3:** about 15 %. It is close to the "buy after vol spikes" family, which overlaps short-vol risk premia. It is not a forecasting edge.

**Overall:** these papers reinforce the lesson from H3, H7, H9 and H10. Desks earn through **risk premia plus disciplined execution and convexity** (Citi's record is about a coin flip with asymmetric payoffs), not through public-data timing rules. If any of the three passes, wrap it in the Citi-style protocol: entry, stop at 1σ of the 20-day spread move, target ≥ 1.5× the stop, and 0.5 % risk per idea. Not investment advice.
