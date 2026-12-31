# Swing council · 03 · Researcher: audit of everything tested (26 Dec 2026)

Read-only. Sources: `docs/RESEARCH.md` §7, `research/findings/`, `research/registry/trials.ndjson` (680 lines, 107
ids), `research/hypotheses/`, `research/checks/`, and the Polymarket branch `origin/claude/project-thread-4obwua`
(H41pm-H48). Nothing was run. Not investment advice.

## 1. What has been tested

OOS = out-of-sample net Sharpe vs the gate's benchmark. Reason: **C** costs eat a real gross effect · **D** right sign,
too weak · **D\*** failed DSR or PBO alone · **H** unstable across halves or gone after ~2015 · **P** premium or drift,
no timing skill · **N** no effect · **O** failed holdout · **A** data artifact · **X** not fillable.

**≤ 1 day** (intraday, overnight, next day): 26

| Market | Ids · OOS · reason | n |
|---|---|---|
| US equities/ETFs, indices | H4 −0.63 N · H22 −0.39 N · H30 −0.91 C · HB20 0.83 D\* · HB26 −1.72 H · HB32 0.27 H · HB36 0.10 H | 7 |
| Rates | HB34 0.47 D\* · HB35 0.28 D · HB51 −0.38 N · HB54 −0.31 N | 4 |
| Vol ETPs | HB23 −0.01 N · HB48 −0.19 N | 2 |
| Commodities, thin futures | H41 0.12 N · HB62 0.22 C | 2 |
| Crypto | H21 −0.29 N · H21b 0.13 N · HB1 −0.16 C · HB2 −1.48 C · HB3 0.37 H · HB4 −0.85 N · HB5 0.02 H · HB6 −0.25 H · HB24 −0.85 C · HB25 0.10 H · HLW2 −0.44 N | 11 |

Plus checks without trials: ETF intraday deviations (C), ETF residuals (H), oil session rules (C), lead-lag scans.

**Swing, 2-20 trading days**: 44

| Market | Ids · OOS · reason | n |
|---|---|---|
| US equities/ETFs, indices | H24 0.11 D · H31 −0.35 N · HB11 0.31 D · HB17 0.45 D · HB21 −0.01 N · HB28 −0.13 H · HB31 0.40 D\* · HB33 0.02 P · HB47 0.09 N · HB61 0.15 C | 10 |
| Rates and FX | H3 −0.20 N · HB12 0.81 D · HB15 0.75 O · HB16 0.43 H · HB19 1.22 P · HB22 −0.20 N · HB37 0.22 H · HB43 −0.20 N · HB44 −0.15 N · HB46 2.06 A · HB49 0.54 D\* · HB50 0.39 D\* · HB52 −0.52 N · HB53 0.18 H · HB55 −0.43 N · HB57 0.15 H · HB58 0.57 D · HB59 0.34 D · HB60 0.27 D | 19 |
| Vol ETPs | H39 −0.10 N · HB63 0.23 C | 2 |
| Commodities | H6 0.18 D · HB14 0.50 D\* · HB29 −0.17 N · HB30 0.38 H | 4 |
| Crypto | H1 −0.45 N · H2 0.55 D · H19 0.45 D · H20 −0.13 N · HB7 0.20 D · HB8 1.21 D\* · HB9 0.14 H · HB10 1.41 D (= HB8) · HLW1 1.01 P | 9 |

Plus EdgeLab E1 BTC −0.21 N, E2 SPY 0.58 P; calendar scan of 54 thin assets (1,188 tests, faded).

**Position, > 1 month**: 28

| Market | Ids · OOS · reason | n |
|---|---|---|
| US equities/ETFs, multi-asset | H7 0.37 D · H8 −0.23 N · H25 0.01 N · H29 −0.32 N · H32 0.00 P · HB27 −0.19 N · HB38 0.08 N · HB40 0.08 N | 8 |
| Rates and FX | H9 0.00 N · H26 0.01 N · **HB13 0.60 passed** (holdout 0.92 vs benchmark; −1,134 € raw on 1 ZT in 2026) · HB18 −0.02 N · HB39 0.15 H · HB41 0.65 H · HB42 0.18 N · HB45 0.53 A · HB56 −0.02 N | 9 |
| Vol ETPs | H27 0.10 P · H33 0.38 D · H34 −0.01 N · H35 0.29 D · H36 0.41 D · H37 0.02 N · H38 0.09 N · H40 0.55 D | 8 |
| Commodities | H5 0.23 N | 1 |
| Crypto | H18 0.24 P · H28 0.84 D\* | 2 |

**Polymarket, to resolution (hours to 4 days)**: H10-H17 (8, all rejected; H13 1.85 = spread artifact); branch H42 1.07 C,
H43 9.83 passed then X (13 % of bets fillable, −0.3 c), H44 −2.62 N, H47 −0.73 N; E3/E3b in quarantine.
**Release forecasts**: H23, consensus rounds 1-3, `fcpit`: nothing beats the consensus.

**Count:** 107 registered (26 / 44 / 28 by horizon, 8 Polymarket, 1 forecast) + 8 on the branch + 3 EdgeLab + ~20
checks. One pass stands (HB13, rates, position horizon); two voided (HB46, H43). **Not one single stock.** All 10 swing
equity tests use ETFs or indices, mostly US-domiciled funds (SPY, IWM, sector SPDRs, iShares country ETFs) that Pau
cannot buy as EU retail. Most swing work went into rates and FX (19 of 44), mainly calendar windows.

## 2. Closest swing calls and a legitimate re-test

Frozen config, data newer than the run and newer than anything printed by mistake.

| Id | Hold | Blocked by | Re-test on |
|---|---|---|---|
| HB8 crypto 30-day trend, long/flat | days-weeks | DSR 0.88 only (placebo 0.003) | data from 26 Dec 2026; first look Dec 2027. HB10 = same signal, paper log from 26 Dec 2026 |
| HB12 Treasury month-end, 3-5 days | 3-5 days | DSR 0.949, PBO 0.47 | month-ends from Jan 2027 (2026 was printed in the UCITS report and HB19) |
| HB49 FOMC window (+HB50) | 2-3 days | DSR 0.93 | the pre-registered 7 clean 2027 meetings (2026 opened early) |
| HB14 energy roll, days 1→5 | 4-5 days | DSR 0.88 | contract prices from May 2024 (EIA stopped; engine records only since v46) |
| HB31 ETF pairs | days-weeks | DSR 0.72 (placebo 0.003) | 2027 only (2026 printed after the gate) |
| H19 crypto cross-sectional momentum | 1-7 days | 3.5 years | 2027 |
| HB11 ETF RSI(2) dip | days | DSR 0.58 (placebo 0.007) | after 25 Dec 2026 |
| HB7 on-chain exchange supply | 1-4 weeks | PBO 0.82, revised labels | point-in-time snapshots from now |

Power: reaching t ≈ 2 on the claimed Sharpe takes (2/SR)² years of new data: HB8 ≈ 3, HB12 ≈ 6, HB49 ≈ 14, HB31 ≈
25, HB11 ≈ 42, longer after shrinkage. Calendar effects with 8-12 events a year can be killed forward, not confirmed in
a career. A stock cross-section gives hundreds of trades a year (correlated; effective count is a guess): a research
reason for the change of course.

## 3. Gaps: classic swing edges never tested

On hand (`research-hist/`, 86 files): Yahoo adjusted daily OHLC of 46 ETFs and ^GSPC (no volume), thin ETFs/futures,
VIX products. No single stocks, delisted names, constituents, earnings dates, float or sectors; `backfill.py` has no
stock function. Whether Pau's purchased 1-minute data holds stocks is unknown.

| Edge | Data needed | Have | Free / cheap source | Traps |
|---|---|---|---|---|
| Stock momentum 12-1, residual (Jegadeesh-Titman 1993; Blitz et al. 2011) | point-in-time universe with delisted names, delisting returns | no | Ken French CRSP portfolios (free, survivorship-free) for a first look; Norgate, Sharadar or EODHD for stocks (tens of US$ a month, check) | today's index members back-tested; missing delisting returns (Shumway 1997); crashes after rebounds (Daniel-Moskowitz 2016) |
| RS and 52-week-high breakouts (George-Hwang 2004; O'Neil, Minervini) | daily OHLCV, unadjusted for filters | no | same vendors | filters on back-adjusted prices; reused tickers; famous traders' records are self-reported winners |
| PEAD, earnings gaps, episodic pivots (Bernard-Thomas 1989; Brandt et al. 2008) | announcement time, gap, volume | no | EDGAR 8-K Item 2.02 time (free, 2004+); XBRL EPS as filed; consensus paid, the gap can stand in | before-open vs after-close; restated EPS; Martineau (2022): PEAD ≈ 0 outside micro-caps |
| Industry momentum (Moskowitz-Grinblatt 1999) | industry returns | 9 SPDRs (H8 rejected 6-12 m) | French 49 industries (free) | coarse tradable proxies |
| Short-term reversal (Jegadeesh 1990; Nagel 2012) | as momentum + spreads | no | French reversal portfolios | liquidity provision: costs, crisis-only (our H30, HB32, HB36) |
| Pullbacks in trends (Connors RSI(2)) | daily stock bars | ETFs (HB11) | vendor | survivorship flatters "above 200-day" |
| Regime filter (index vs 50/200-day, breadth) | index; breadth needs universe | index yes | stock file | a component, not an edge (H7, H18, H32 cut risk only) |

Costs, Spain-resident IBKR, US stocks: tiered ~US$0.0035/share plus fees ≈ 0.5-2 bp on a US$5-10k order; half-spread
1-3 bp in S&P 500 names, 10-50 bp in small caps. Assume 10 bp a side for large caps, 20-30 bp for US$1-5 bn names on gap
days, report 2×; hold USD. Outside the backtest but decisive: savings tax (19-30 %) and the two-month rule (a loss is
not deductible if the same listed security is rebought within two months). Check with an adviser.

## 4. Next tests, pre-registrable

**Step 0** (hours, no trial, §0 stage 1): Ken French portfolios, 2000-12 vs 2013-25: big-cap winners minus losers,
short-term reversal, 1-month industry momentum. If big-cap legs are ≤ 0 in the second half, drop Tests 1-2 before buying data.

**Common rules** (one stock file with delisted names serves all three): top 500 US common stocks by market cap at each
month end, unadjusted price > US$10, 20-day dollar volume > US$20 M; signal at close, fill next open; ≤ 10 equal
positions; costs as §3; research 2003-Dec 2025, holdout Dec 2025-Dec 2026 sealed; benchmarks: equal-weight universe at the
same exposure and S&P 500 exposure-matched, plus absolute CAGR and max drawdown; placebo: random entry days, same stocks.

1. **RS breakout with a regime switch** (highest expected value; about a week once data exists). Entry: 252-day closing
   high, 126-day return in the top quintile, S&P 500 above its 200-day. Exit: close below the 20-day low; stop entry − 2 ×
   ATR20. Grid 4: lookback {126, 252} × exit {20-day low, 50-day average}. Kill: net ≤ 0 in 2003-14 or 2015-25, > 60 %
   of P&L from 5 % of trades, or Sharpe ≤ 0 at 2× costs.
2. **Pullback in uptrending large caps** (fastest, same file). Entry: above the 200-day, RSI(2) < {5, 10}, index above
   its 200-day. Exit: close above the 5-day average, or 10 days. Grid 4. Prior: HB11 (0.31 on ETFs). Kill: as 1, or if
   2008 and 2020 carry it (HB36 pattern).
3. **Earnings-gap continuation** (highest gross, slowest: EDGAR dates to build). Cap > US$1 bn; first session after an
   8-K Item 2.02 opening ≥ {4, 8} % up on ≥ 3× 50-day volume; enter next open; hold {10, 20} days; stop at the gap-day
   low. Grid 4. Extra placebo: same gaps without earnings. Kill: either half ≤ 0, or no edge over non-earnings gaps.

Prior (guess): 5-10 % each for a real net edge, less for clearing the gate. Three rejections is the likeliest outcome;
the gain is answers in weeks, not years.

## 5. Machinery: keep, add, freeze

- **Keep:** gate and thresholds, trial registry, TOMLs, `test_lookahead.py`, `bt`, and the signal register as the daily
  paper book for any stock candidate and the 2027 forward tests (HB8, HB12, HB49); HB13 stays there (position, not swing).
- **Add:** one stock vendor backfill, EDGAR 8-K dates, the Ken French library; a universe-at-same-exposure benchmark
  and a random-entry placebo in `bt`/`gate`.
- **Freeze** (code kept, no runs): EdgeLab (§6: neural nets only after a simple rule passes), Polymarket, crypto
  intraday and wallets, release forecasting (v62), VIX ETPs (not buyable), oil intraday rules, `explore` on macro.
- **Stop refreshing:** `pm_*`, weather, `hl_wallets`, Binance 1-minute/spot, Deribit, `cftc_legacy`, `squeeze_gex`,
  `eia_futures`. Keep `yahoo_daily`, FRED, `fomc_scheduled`, crypto daily (HB8) and the engine recorder.
- **Fronts go from about ten to three:** stock swing tests, the 2027 forward tests, the terminal.
