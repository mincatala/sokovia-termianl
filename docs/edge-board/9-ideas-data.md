# Edge board · 9 · Data-first ideas for US markets and macro (24 Dec 2026)

Thinking only: no data opened, no trial spent. I read the series ids from `research/sokoresearch/backfill.py`.
Every prior below is a guess for "net OOS Sharpe ≥ 0.3 that passes the gate". Not investment advice.

## What we actually hold (from the code)
* `fred_daily`: DGS2, DGS10, DTWEXBGS and six H.10 FX rates. `fred_weekly`: ICSA, CCSA, GASREGW, DFF, ADP.
* `alfred_*`: PAYEMS, CPILFESL, UNRATE (1999+), CPIAUCSL, CPIUFDSL (2008+), ADP (2022+). **The vintage dates are exact release dates, known at the time.**
* `yahoo_daily`: ^GSPC, GC=F and 45 ETFs with **open, high, low, close** (SPY QQQ IWM TLT IEF SHY LQD HYG TIP GLD UUP FXE FXY, sectors, countries).
* `squeeze_gex`: price, **DIX**, GEX (2011+). `cftc_legacy` (10 markets), `eia_futures` C1-C4 (to Apr 2024), `rates_3m`, `zq_daily` (2023+).
* **Not held:** VIX, credit OAS, BAA/AAA, H.4.1, auction sizes. Where an idea needs one, it says so (all are a single free download).
* How we can trade from Spain: CME micro futures (ES, NQ, RTY, ZN, MCL, MGC, FX micros). ETFs are used only as signals or as price proxies.

## The lens
A price chart cannot tell you (a) **the date** a known group of traders must trade (calendars, rolls, expiries, releases),
(b) **who holds what risk** (dealer gamma, dark-pool buying), or (c) **what a slow market hasn't priced yet** (macro levels).
H1-H21b mostly asked "does signal X predict tomorrow's direction?". Most ideas below ask about *when*, *how much it moves* or *who is forced*.

## Ideas (one config each, fixed before any look)

| # | Data | Question | One-config backtest | Prior | Why it could have been missed |
|---|---|---|---|---|---|
| 1 | eia_futures C1/C2 | Do commodity index funds (GSCI/BCOM roll on business days 5-9) pay for the calendar spread? | Short C1 / long C2 in WTI from business day 1 to day 5, then flat. 2011-Apr 2024 only (Mou 2010 published it). Cost 2 ticks per leg. | 15 % | H5 traded the *level* of carry, not the *date* of the roll. Forced flow, structural. |
| 2 | squeeze_gex + yahoo OHLC | Our true finding: GEX predicts range. Does it also set the sign of **open→close** after an opening gap? | Top GEX tercile: fade the gap from open to close. Bottom tercile: follow it. Neutral otherwise. ES, 2 bp round trip. | 12 % | H4 tested close-to-close. Dealer hedging acts *inside* the day, which is where H3/H4 said the information goes. |
| 3 | squeeze_gex (DIX) | Does dark-pool buying (high DIX) come before S&P gains over weeks? | 5-day average DIX z vs 1 y > +1 → long ES 20 days, else flat. Scored against exposure-matched buy and hold, **2018+ only** (white paper 2017). | 8 % | DIX is in the file and has never been used. |
| 4 | alfred release dates + ^GSPC + FOMC dates | Announcement-day premium (Savor-Wilson 2013): is the stock premium paid on CPI/NFP/FOMC days? | Long ES at the close before each release, out at the release-day close. 2014-2026. Exposure-matched benchmark. | 15 % | Uses ALFRED for *dates*, not values. It is a risk premium paid on dates, not skill: say so if it passes. |
| 5 | ^GSPC | Turn-of-month cash flows (payroll, pension contributions). | Long ES from the close of day -2 to the close of day +3, else flat. **1990-2026 is all after publication (1988).** | 15 % | Too "old" to look new. Each extra calendar rule costs DSR, so test this one only. |
| 6 | squeeze_gex + ^GSPC | Monthly OpEx releases dealer gamma: does range jump in the week after OpEx, more when GEX was high? | Diagnostic first: range ratio after/before OpEx by GEX tercile. Trade only if it holds: short-range proxy = flat ES in the post-OpEx week (risk reducer). | 10 % | Joins the true GEX→range fact with a known date. |
| 7 | squeeze_gex + ^GSPC OHLC | Vol targeting with a *forward* risk forecast: size ES by GEX-implied range instead of 20-day realised vol. | Two arms fixed now: realised-vol target vs GEX+RV target, same 12 % vol. Pass = Sharpe gain ≥ 0.1 over the RV arm. | 12 % | Turns a "true but not tradable" result into position sizing, not timing. |
| 8 | fred_weekly ICSA + DGS2/DGS10 | Macro momentum for bonds (AQR 2017): rising claims trend → long duration over months, not days. | 4-week vs 26-week claims average up 10 % → long ZN 8 weeks. Benchmark: same-exposure long ZN. | 10 % | H3 looked at days after a surprise. This uses a slow *level* that the market may price late. |
| 9 | alfred PAYEMS vintages + ICSA, ADP | Are payroll revisions to past months predictable, and does the 2y price that? | Predict the 2-month net revision from claims; when large, hold ZN from the close before NFP to the close of NFP day. | 5 % | Revisions are never forecast here; consensus is about the headline. |
| 10 | GASREGW + alfred CPI + TIP, IEF | Gasoline makes headline CPI almost known. Does TIP minus IEF move before CPI in line with the gasoline nowcast? | Gasoline nowcast of the headline CPI gap → TIP/IEF ratio over the 5 days before CPI. Diagnostic: no futures express it cleanly. | 6 % | Inflation carry is mechanical, and nobody here has checked whether it is fully priced. |
| 11 | yahoo UUP, FXE + SPY, EFA | Month-end FX hedge rebalancing (Melvin-Prins 2015): when US stocks beat foreign stocks during the month, foreign holders sell USD into the fix. | SPY−EFA month to date in the top quintile → short USD (6E micro) on the last 3 days. 2016+. | 12 % | Different market from the board's stock-bond rebalancing test. Same forced-flow logic. |
| 12 | rates_3m + fred_daily FX | Policy momentum, not carry: does the 6-month *change* in 3m rates predict FX? | Long the top 2 / short the bottom 2 of 7 currencies by 6-month rate change, monthly. | 8 % | H9 used rate levels. Rate changes are what a central bank signals. |
| 13 | eia_futures RBOB, HO, WTI | Refiners hedge on a schedule. Does the 3-2-1 crack mean-revert vs its seasonal norm? | Crack z vs the same calendar month over 5 years beyond ±1.5 → fade it for 20 days. 1990s-2024. | 8 % | Commodity spreads were never tested, only outright carry. |
| 14 | alfred CPILFESL + SPY, TLT | Does stock-bond correlation turn positive when core inflation > 3 %? Can that cut 60/40 drawdowns? | Core y/y first print > 3 % → swap half of the bond leg into cash. Benchmark: same-vol 60/40. | 12 % (risk reducer) | Uses real-time first prints, so no hindsight of revised CPI. |
| 15 | yahoo HYG, IEF, SPY | Does credit lead stocks? HYG after hedging duration with IEF diverging from SPY over 20 days. | Credit 20-day return minus beta×SPY < −1σ → flat ES 20 days, else long. Exposure-matched. | 7 % | Credit spreads aren't held, but HYG−IEF is a proxy we have. |
| 16 | ^GSPC + FOMC dates | FOMC-cycle even weeks (Cieslak-Morse-Vissing-Jorgensen 2019). | Long ES in weeks 0, 2, 4, 6 of the cycle. **2019+ only**, about 55 meetings. | 7 % | Different from pre-FOMC drift (a known trap). The short history counts against it. |
| 17 | ^VIX (one Yahoo symbol, same code) + OHLC + GEX | Variance premium vs GEX-forecast range: is VIX rich when GEX says calm? | Diagnostic only: VIX²/21 minus the GEX-forecast variance → next-month ES. No short-vol trade (trap). | 6 % | Needs one download. Joins our forecast with the market's. |

**Not proposed:** H.4.1 liquidity → S&P (a trap and not held), ZQ vs the Fed path (2023+ is too short, and it is the "over-pricing hikes" trap), COT variants (H6).

## Bias check
* **Inversion:** running all 17 is how we would make sure of failure: 221 → 238 trials and a higher DSR bar for everything. Run 5, booked as one family.
* **Survivorship and publication:** 1, 3, 4, 11, 16 are scored only after their papers came out. 5 is old enough that the whole sample is after publication.
* **Premium vs skill:** if 4 or 5 pass, they are premia paid on known dates. Useful for sizing, not proof of skill.
* **Kill (fixed now):** a favourite with OOS net Sharpe < 0.2, or with the wrong sign in 2 of 3 subperiods, is dropped with no variants.

## Five favourites
1 (index-roll front-running), 2 (GEX-gated gap), 4 (announcement days), 5 (turn of month), 3 (DIX).
The first two use something we know is true (forced dates, dealer gamma). The last three are cheap single-config checks on data we have never used.
