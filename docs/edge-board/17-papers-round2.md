# Edge board · 17 · Sell-side papers, round 2 (24 Dec 2026)

Read only (nothing changed in Drive). No data touched, no trial spent. Not investment advice.

## Inventory
- **"Papers" (18il4…):** 34 search pages gave **3,340 unique files**, from 17 Dec back to 13 Oct, and the listing had not ended. A `fullText` probe found files from Feb and Aug 2026 too, so the true count is probably 5,000+; listing stopped. ~60 % are single-stock or sector notes; most of the rest are dailies, ZeroHedge/Market Ear write-ups, outlooks and CB previews.
- **"Papers" (1tvh…):** 3 files, Mar 2026 (BoE, ECB, a global strategy view).
- Candidates picked by title (backtest, rule, flows, stress, seasonality); boards 11/13 papers skipped.

## New papers read (9)
| Paper | Rule disclosed? | Evidence | Free data? |
|---|---|---|---|
| S. White via ZH, *Copper/Gold ratio pivotal for Treasuries* (26 Nov) | Loose: rising ratio leads 10y yield / term premium | Chart; broke Q3 2023 | Yes |
| BTIG Krinsky, *Ghost of VIXmas Past* (13 Dec) | NDX −3 % day, then +1 % closing > 2 % below prior high, 5–25 % below 200 DMA | 10 d negative 100 %, 40 d 91 %; **4 clusters since 1990** | Yes |
| BofA *Monthly rates models, Nov '26* | Fair value: curve PCs on Fed funds + macro factors; SOFR−IORB vs liquidity/GDP | In-sample, no horizon | Partly |
| MS quants via ZH, *Six for six after the last hike* | Low PEG 12 m after final hike | 6 events, 2000 carries it | No |
| Market Ear, *Learn to love VIX 30* | VIX > 30/35 → better 12 m SPX returns | Quoted | VIX yes |
| Pictet T&S, *December seasonality* (27 Nov) | SPX > +10 % YTD at end-Oct + red November → December up **11/11 since 1928**; "Enhanced Seasonality" (vol-adjusted same-month returns) | Hit rates; backtest chart only | Yes |
| GS Fishman, *Japanese flow data* (8 Dec) | No; MoF ITS by investor type | Descriptive | Yes (MoF) |
| GS *Market Stress Monitor* (9 Dec) | Indicators ÷ full-sample mean, averaged by segment then overall | Percentiles | Partly |
| GS Quinn, *Nasdaq futures 2.7 % reversal* (10 Dec) | No; CFTC flows + desk funding data | Narrative | Partly |

**Plainly:** none shows an OOS record. The two precise rules (BTIG, Pictet) rest on ≤ 11 events, too few for the gate.

## Pre-registrable hypotheses (ranked by prior × data)

**H25 · Same-calendar-month seasonality across our 46 ETFs** (Pictet "Enhanced Seasonality"; Heston-Sadka / Keloharju et al. in the literature)
- Rule: at each month-end, rank the 46 ETFs by their average return in the *coming* calendar month over the previous 10 years (expanding window, at least 8 years of history). Long the top 9, short the bottom 9, equal weight, rebalanced monthly. Cost 5 bp per side.
- Data: Yahoo adjusted closes of the 46 ETFs (have).
- Benchmark: equal-weight long-short at zero.
- Placebo: ranks built on a randomly permuted month label.
- Kill: OOS net Sharpe < 0.3, DSR < 0.95 or PBO > 0.5; or corr with H8 momentum > 0.5.
- Prior **10 %**: documented in stocks, weaker in ETFs.

**H26 · Copper/gold momentum → 10y direction** (Simon White)
- Rule: at month-end, if the 3-month log change of HG=F/GC=F is > 0, go short IEF for 1 month; if < 0, go long. 2001+.
- Data: Yahoo HG=F, GC=F, IEF; FRED DGS10.
- Benchmark: the same position from IEF's own 3-month trend (the H7 part); H26 must add to it.
- Placebo: block-bootstrapped ratio.
- Kill: incremental Sharpe over the IEF-trend benchmark < 0.2 OOS, or the wrong sign in 2 of 3 subperiods.
- Prior **6 %**: the author concedes the 2023 break; the ratio mostly tracks growth momentum yields already price.

**H27 · VIX > 30 conditional equity premium** (Jefferies/Bilello via Market Ear)
- Rule: when VIXCLS closes > 30 and no position is open, go long SPY at the next close and hold 63 days. Flat otherwise.
- Data: FRED VIXCLS, Yahoo SPY, 1993+.
- Benchmark: SPY on random entry days with the same holding period.
- Placebo: entries at VIX 20–25.
- Kill: fewer than 20 non-overlapping episodes (likely), or excess return over the random-entry benchmark with bootstrap p > 0.05.
- Prior **5 %**: a crash-risk premium, ~12 episodes since 1993; better frozen forward (`signals freeze`) than spent as a trial.

**Not testable:** BTIG failed bounce (4 clusters) and Pictet conditional December (11 years): freeze forward only. MS last-hike factor needs paid data.

## Information worth showing (not signals)
1. **Japan MoF portfolio flows by investor type** (monthly ITS: trust accounts/GPIF foreign bonds, investment trusts foreign equities, banks/lifers). Free from mof.go.jp. Screen: **FX › DOLLAR REGIME**, one line beside foreign official custody.
2. **Copper/gold ratio vs 10y term premium**, one chart. All inputs are already in the engine (HG=F, GC=F, THREEFYTP10). Screen: **Bonds** (term-premium panel).
3. **Credit ETF NAV premium/discount (HYG, LQD)**, from the free iShares daily NAV. The GS stress-monitor input we lack (OAS, SOFR−IORB, STLFSI, OFR are in). Screen: **Macro › liquidity/credit** stress block.

## Bottom line
Round 2 adds almost nothing: precise rules are anecdotes (n ≤ 11); real models are in-sample or paid. Only H25 merits a trial; H26 only as a cheap check against H7. No seasonality test exists in `docs/RESEARCH.md` yet, so H25 is new ground.
