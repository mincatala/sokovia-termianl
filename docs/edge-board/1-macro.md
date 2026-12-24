# Edge board · 1 · Macro & event-driven seat

24 Dec 2026. Position paper, no new tests run, no trials registered. Not investment advice.

## Thesis
Macro edge as *directional forecasting after the fact* is dead for us: consensus and Polymarket already hold our information (H10/H11), and the 2y reprices inside the release day, not after the close (H3). What survives is *when* risk arrives, not *where* prices go: scheduled releases concentrate variance, and the reaction is inside the day. We should (1) use the macro calendar and regime for **risk timing** of exposures we would hold anyway, and (2) **pre-register now** an intraday post-release test that only the live recorder can answer, and not look at it until enough events exist.

## Who pays and why it persists
* **Risk timing:** nobody "pays" a premium in the usual sense. The gain comes from cutting exposure when expected variance is highest relative to expected return. Event-day variance is public, but mandate-bound holders (benchmarked funds, pensions, target-vol products that rebalance on *realised* vol) cannot or do not cut ahead of a known date. It persists because it is a constraint, not an information gap. Descriptive fact (DGS2, 2010+, no returns computed): on 419 payrolls/CPI/unemployment days the daily 2y change has σ 6.7 bp against 4.3 bp on other days, about **2.4× the variance** on ~10 % of days.
* **Intraday continuation:** dealers take the first flow and lay it off over hours; slower accounts (real money, CTAs on intraday bars, Europe-closed or Asia-open desks) act after the first 15-60 min. The post-announcement-drift literature puts it in the first hours, which is what H3's close-to-close test could not see. It persists only if it is too small for high-frequency players and too fast for daily players; that middle band is exactly what a 15-min recorder can measure.

## What data we have / need (and cost)
| Need | Have | Gap · cost |
|---|---|---|
| Release dates + first prints | ALFRED 1999+ (`alfred_releases`, `alfred_more`) | none |
| Daily rates, FX, ETFs | `fred_daily`, `yahoo_daily` (SHY/IEF/TLT/SPY, open and close) | none |
| Regime and recession probability, point in time | HMM and recession A model in `collector.mjs`, OOS paths in `fchist` | needs a frozen point-in-time series per month (free, engine already computes it) |
| **Consensus history** | ForexFactory current week only | **the recorder must archive FF consensus every week** (free, time). Without it our "surprise" stays a model proxy |
| **Intraday rates around releases** | recorder: rates every 15 min since 23 Dec 2026 | ~120 high-impact US releases a year; a usable sample (≥ 150 events) means **mid-2028**. Free; costs only patience and engine uptime on the PC |
| Executable instrument | none needed now | e.g. CME micro yield futures or 2y Treasury ETFs; real spreads and fees must be checked by the owner, not assumed |

## Top 2 research directions

### D1 · Event-calendar risk scaling (testable now on daily data)
**Pre-registrable hypothesis:** a base exposure fixed in advance (60/40 SPY/IEF, and separately the H7 trend book) scaled to a target variance using a forecast that adds a known release/FOMC-day multiplier (estimated on expanding data only) and the HMM regime state, has a higher Sharpe and smaller max drawdown than the same book scaled with realised vol alone, net of costs, out of sample.
* **Scoring:** against the realised-vol-scaled version of the same book, not against cash or buy and hold. One base book plus one alternative, **≤ 4 configs total**, declared in the TOML before the run.
* **Expected size vs costs:** a modest Sharpe gain (order 0.05-0.15) from roughly 25 extra rebalances a year. With ETF costs of a few bp per change this is plausibly net positive, but it is small.
* **Kill criterion:** Sharpe improvement under 0.05, or bootstrap p > 0.10, or the gain is only in the 2008/2020 subperiod. Then macro risk timing is closed for good: the terminal shows event variance as information and nothing more.

### D2 · Intraday post-release continuation in the 2y (pre-register now, test in 2028)
**Pre-registrable hypothesis:** for US CPI, core CPI, payrolls and FOMC decisions, the 2y yield change from release+15 min to release+4 h has the same sign as the change from release to release+15 min more often than chance. The signed continuation, net of an assumed round-trip cost of 0.3 bp, is positive. Surprise is measured against the **archived FF consensus**, not our model.
* **Freeze it today:** write the TOML, hash it into `signals.ndjson`, and set the evaluation date as the first day the recorder holds ≥ 150 qualifying events with < 5 % missing bars. Nobody looks at the intraday release data before that date. This is the only way to get a clean, low-DSR test out of our own data.
* **Expected size vs costs:** release-window 2y σ is about 6-7 bp. If 10-20 % of the first move continues, the gross gain is about 1 bp per event against an assumed ~0.3 bp cost. It is marginal but it is the right order of magnitude, unlike H21 (4 bp vs 14 bp).
* **Kill criterion:** hit rate ≤ 52 % or net mean ≤ 0 at the evaluation date, with no extensions or re-cuts. Also kill it if recorder uptime over release windows is < 90 % (the data cannot answer).

## Biggest risk of my own proposal
D1 is a well-known idea (vol-managed portfolios) that often fails out of sample (Cederburg et al. 2020), and "lower drawdown" can just mean a lower average exposure. It must be scored at equal average exposure, or it repeats H18's lesson ("cuts risk, not skill"). D2's risk is the operations: a home PC recorder with gaps on exactly the days that matter, and 15-min bars that may be too coarse if the continuation ends within 30 min. Both directions also produce small gains. If the board needs a large return source, neither is it, and I say so up front.

## What the board should STOP doing
1. **Stop testing our forecasts against markets** (Polymarket buckets, fed funds futures, bonds after the close). H3, H10-H12, H15 and H16 all show the market already has it; more variants only burn DSR (221 trials).
2. **Stop treating a true-but-small effect as a signal family to tune.** H4's vol finding is risk information, not a trade. Feed it to D1 and do not re-mine its direction.
3. **Stop running tests on short histories just because the data is there.** Freeze the hypothesis first, then let the recorder accumulate data. Cut the number of new trials per month and spend them only on pre-registered work.
4. **Stop calling the A-grade recession model an edge.** It beats the base rate, not credit spreads. Use it as a regime input (D1), not as a trade.
