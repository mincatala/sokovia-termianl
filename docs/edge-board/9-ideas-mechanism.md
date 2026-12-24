# Edge board · 9 · US/macro ideas, mechanism first (24 Dec 2026)

Thinking only: no data touched, no trial spent. Not investment advice. **Every prior is a guess**: the chance the idea
earns net OOS Sharpe ≥ 0.3 after publication, from one pre-registered config. Excludes H1-H21b and the three tests
already fixed in `8-us-sintesis.md` (month-end rebalancing, auction concession, post-FOMC drift) and month-end duration extension.

**Method.** Start from a mechanism (who must trade, or who pays for what), name the loser, then check the data. Outside
view: published calendar/flow anomalies keep roughly half their effect after publication (McLean-Pontiff), and most
fall below retail cost. So a named payer gets a ~10-15 % prior. A slow directional macro signal gets 3-5 %. A risk
premium may pay, but it is **not skill**, so it is flagged **RP**. "Micro" = CME micro contract: MES (S&P), MNQ, M2K
(Russell), 2YY/10Y (micro yields), MGC (gold), M6E (euro), VXM (mini VIX).

## The ideas

| # | Mechanism · who loses | Data (recap §4) or free | One config to backtest | Prior | Micro |
|---|---|---|---|---|---|
| 1 | **FOMC-cycle even weeks.** Fed news comes out in weeks 0, 2, 4 and 6 after each meeting (board meetings, leaks), and the equity premium is paid in those weeks (Cieslak-Morse-Vissing-Jorgensen 2019). Loser: no forced loser, so it is partly **RP** for Fed news risk. | `yahoo_daily` ^GSPC, FOMC dates (public) | Long MES in even weeks, flat in odd weeks. Compare with exposure-matched buy and hold. Score 2019-2026 only | 10 % | MES |
| 2 | **Overnight vs intraday split.** Market makers want pay for holding inventory while the cash market is closed. Retail and opening-auction flow push the open up and the day fades. Loser: intraday traders who pay the open. | `yahoo_daily` (open known) ^GSPC, ETFs; ES trades nearly 24 h | Hold from close to open, flat from open to close, net of 1.5 bp per round trip. Score 2010+ | 8 % (costs eat most of it) | MES/MNQ |
| 3 | **Turn of month.** Payroll, 401(k) and pension contributions land on fixed dates, so there is forced buying from day -1 to day +3. | `yahoo_daily` | Long MES on days -1..+3, otherwise flat, vs exposure-matched. Score 2000+ (published 1987) | 12 % | MES |
| 4 | **Pre-holiday.** Short sellers and market makers cover before a closure, and liquidity is thin. | `yahoo_daily`, NYSE holiday calendar | Long MES from the close 2 days before each holiday to the close the day before. About 9 events a year | 8 % | MES |
| 5 | **Tax-loss selling (December), rebound (early January).** The tax rule forces people to sell small-cap losers before year end. Loser: taxable investors who sell at a discount. | `yahoo_daily` IWM vs SPY (add ^RUT free) | Long M2K / short MES from 15 Dec to the 5th trading day of January. Score 2000+ | 8 % (one event a year) | M2K/MES |
| 6 | **Leveraged-ETF close rebalancing.** 2×/3× and inverse ETFs must buy into up days and sell into down days in the last 30 minutes. Loser: their holders. | **Needs intraday data**: Yahoo 60-min (about 2 y free), or the PC recorder going forward | Midday return sign → hold MES for the last 30 minutes, on days when \|move\| > 1 % | 10 % (data too short) | MES/MNQ |
| 7 | **OPEX week.** Dealer hedges decay into monthly expiry (pinning, charm). The week after expiry releases them. Not the GEX level of H4. | `yahoo_daily`, third-Friday dates, `squeeze_gex` | Long MES in OPEX week, flat in the week after, vs exposure-matched. Score 2011+ | 7 % | MES |
| 8 | **VIX term structure.** Insurance buyers overpay when VIX < VIX3M. In backwardation the premium flips. **RP**. | FRED VIXCLS, VXVCLS (2007+) | Hold MES only when VIX/VIX3M < 1, flat otherwise, vs exposure-matched | 15 % as RP, ~3 % as skill | MES, VXM |
| 9 | **Credit leads equity.** Bond investors are better informed and slower to panic, and stale ETF pricing adds lag. Loser: equity holders when HY spreads widen while VIX is calm. | FRED BAMLH0A0HYM2 (**check depth**: ICE history on FRED was cut; fallback DBAA-DGS10), VIXCLS | 20-day change in HY OAS in its top 20 % while VIX < median → MES flat for 20 days | 7 % | MES |
| 10 | **Treasury cash rebuild after a debt ceiling.** TGA refills with bills, reserves and RRP drain, and risk assets soften. Loser: no forced one; liquidity. | `fred_weekly` WTREGEN, RRPONTSYD, WRESBAL | Episodes 2011-2025 (n ≈ 7): short MES for the 8 weeks after a ceiling is resolved. **n too small to pass DSR**, diagnostic only | 3 % | MES |
| 11 | **Mid-quarter tax date and repo squeeze.** Corporate tax (15th of Mar/Jun/Sep/Dec) moves deposits into the TGA, SOFR rises against IORB (Sep 2019), and front-end yields cheapen. | `fred_daily` SOFR, IORB/IOER, DGS2 | 2y yield change from day -2 to day +2 around tax dates vs other 4-day windows. Score 2018+ | 5 % | 2YY |
| 12 | **Year-end G-SIB window dressing.** Banks shrink balance sheets in December to cut their surcharge score, so repo and Treasury liquidity dry up, then relax in January. Loser: those who need balance sheet at year end. | `fred_daily` SOFR, DGS10/30 | 30y-2y curve move from 1 Dec to the last day vs 2-15 January. One config, 2015+ | 5 % | 10Y/2YY spread |
| 13 | **Term-premium mean reversion.** Duration holders demand more when the premium is at an extreme. Slow **RP**. | FRED THREEFYTP10 (Kim-Wright) or ACM (free NY Fed) | Premium z (10 y window) > 1 → long 10Y for 3 months; < -1 → short | 6 % | 10Y |
| 14 | **Claims turning point.** Consensus anchors on payrolls and is slow to read deteriorating claims. The 2y underprices cuts. | `fred_weekly` ICSA (or ALFRED vintages), DGS2 | 4-week average claims > 15 % above its 52-week low (first print) → long 2YY for 3 months. Few episodes | 5 % | 2YY |
| 15 | **HMM regime → asset tilt.** Investors set allocations by narrative. A filtered regime tells growth from inflation phases sooner. | Engine HMM on CFNAI/core CPI, **re-estimated point in time** with ALFRED | Each month: MES vs 10Y vs MGC weights by the filtered regime state, rule fixed in advance | 4 % | MES/10Y/MGC |
| 16 | **Copper/gold ratio → 10y yield.** The commodity market prices growth before the bond market. | GC=F; add HG=F (Yahoo, free); DGS10 | 20-day change in copper/gold ratio → sign of 10Y position over the next 20 days | 4 % (popular, 2020s noise) | 10Y |
| 17 | **Real yield vs gold residual.** Gold drifts back to its fair value against DFII10. | DFII10, GC=F | Regression residual z over 3 y > 2 → short MGC, < -2 → long | 3 % (link broke in 2022: central-bank buying) | MGC |
| 18 | **DIX (dark-pool short volume).** Market-maker short sales against buy orders show hidden demand. Never tested. | `squeeze_gex` DIX | DIX 5-day average in its top 20 % → long MES for 20 days, vs exposure-matched. Score 2018+ (published 2017) | 5 % | MES |

## Red team (inversion and bias check)
- **How to guarantee failure:** run all 18. That is about 18 more trials on top of 221, and the DSR bar rises for all of them. Pick at most 4-5, each with one config written down before any data is looked at.
- **True but not tradable:** #2 and #6 are intraday effects. Cost at MES size (≈1 tick + commission, ~1-1.5 bp per round trip, a *guess*) is the kill line, as in H21.
- **Calling a risk premium skill (#1, #8, #13):** score these only against exposure-matched buy and hold. A pass there says "cheaper beta", not edge.
- **Survivorship and narrative:** #9, #16 and #17 are stories that fit 2008 and 2020. Score them only out of sample, and only after publication.
- **Second-order:** the calendar effects (#3, #4, #5, #7) are known to every desk. If they survive, it is because they are small. Honest value at micro size is a few hundred euros a year each (*guess*). Combined as one calendar book, the Sharpe could be higher than any one alone (low correlation, *guess*). That would itself be one pre-registered trial.

## Kill rule for each idea, fixed now
Net mean ≤ 0, or bootstrap p > 0.05, or the effect lives only before the publication year, or fewer than 30 events.
