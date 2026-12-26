# Research: database and the edge workflow

The terminal collects a lot of data. This is how it is kept over time and how an idea becomes, or does not
become, part of the terminal. The rule: **only a result that passes the gate is integrated, and the
terminal-organizer decides where it goes.** Not investment advice.

## 1. Database (on the PC, never in the repo)

```
~/.terminal-geomacro/db/
  raw/<type>/<UTC day>.ndjson.gz   written by collector.mjs (v45), append only
  pq/<type>/<UTC day>.parquet      python -m sokoresearch compact
  hist/<dataset>.parquet           python -m sokoresearch backfill <name|all>
```

* **Point in time.** Every row carries `tk`, the UTC time we knew the value. Backfills also carry `ts`, the
  time the value refers to, and a conservative `tk` (daily data: end of the day plus a lag). Research code joins
  on `tk` only (`bt.asof`). Revisions are new rows; nothing is overwritten. Official macro vintages stay in
  `official.json` as before.
* **What the engine records** (`REC_T` in `collector.mjs`, minimum gap per key, and only when something changed):
  Hyperliquid context per market (mark, funding, OI, volume) every 5 min; the whole Hyperliquid catalogue with
  funding and OI hourly; liquidations as they come; leverage, GEX, Polymarket and US rates every 15 min;
  Treasury, sectors, on-chain and the calendar hourly; nowcasts, dots and macro on every new value; `mkt` every
  6 h. A few MB a day. `"rec": false` in config.json turns it off.
* **Backfills** (free history): DefiLlama stablecoins (2017+), Coin Metrics price/mcap/MVRV, Hyperliquid funding
  (2023+) and 1 h candles, Binance funding and 8 h klines (2019+), spot ETF flows from the engine's `chain.json`.
  Since v50 also: FRED daily rates and FX (`fred_daily`), ALFRED vintages of payrolls, core CPI and unemployment
  since 1999 (`alfred_releases`, first prints point in time), EIA NYMEX contracts 1-4 for WTI, heating oil, Henry
  Hub and RBOB (`eia_futures`, 1983-2024: EIA stopped publishing them), CFTC legacy COT for 10 markets since 1986
  (`cftc_legacy`, known the Monday after the report), SqueezeMetrics GEX since 2011 (`squeeze_gex`) and Yahoo daily
  OHLC for ^GSPC and GC=F (`yahoo_daily`). FRED, ALFRED and EIA answer curl but not urllib or a custom user agent.
* **Query:** `python -m sokoresearch sql "select coin, avg(funding) from raw_hluniv group by 1 order by 2 desc limit 10"`.
  Views: `raw_<type>` and `hist_<dataset>`.

Setup once on the PC: `pip install -r research/requirements.txt`, then `cd research` and
`python -m sokoresearch backfill all`.

## 2. Hypotheses are registered before they are tested

One file per idea in `research/hypotheses/<id>.toml`: hypothesis, who pays for it (if nobody, it is not an edge),
data, universe, horizons, costs, benchmark. Write it first; the gate refuses an unregistered id.

## 3. The test (`research/sokoresearch`)

* `bt.backtest`: a position decided at t is held from t+1 (`delay`), costs on every change of position
  (`COSTS_BPS` per venue), funding carried on perps. Timing signals are measured against buy and hold scaled by
  the strategy's own past exposure, so a long-only signal does not get credit for the market's drift.
* `bt.wf_select`: walk-forward, expanding window, purged by the label horizon plus an embargo. Each fold picks
  the configuration on its train window only.
* The last 365 days (180 for short histories) are a **holdout**, opened once per hypothesis and only if the
  research stage passes. After that the hypothesis needs data newer than that run.
* Every configuration ever run is a trial in `research/registry/trials.ndjson` (in the repo, so the count cannot
  be reset). The Deflated Sharpe Ratio uses all of them: trying more variants makes passing harder.
* `research/tests/test_lookahead.py` proves the conventions (no peeking in `asof`, same-bar signals have no edge
  after the delay, costs, purging, the gate rejects noise, compaction survives a crash). Run it after any change.

## 4. The gate (fixed thresholds, `gate.TH`)

| Stage | Pass if |
|---|---|
| Research (OOS, net) | DSR ≥ 0.95 · PBO ≤ 0.30 · Sharpe > 0 · ≥ 2 of 3 subperiods > 0 · bootstrap p ≤ 0.05 · placebo p ≤ 0.05 |
| Holdout | net Sharpe of the research-chosen config > 0 |
| Family | Benjamini-Hochberg, q = 0.10, over every hypothesis tested (`status`) |

`python -m sokoresearch test <id>` writes `research/findings/<id>.md|json`. `python -m sokoresearch status`
lists them all after the FDR. Outcomes: `rejected` (with the reason), `candidate`, `promoted`.

## 5. From «promoted» to the terminal

1. Paper trading first, in the **live signal register** (`python -m sokoresearch signals freeze|score|show`,
   `sokoresearch/signals.py`). Every hypothesis whose last result is «promoted» or «candidate» gets its decision
   frozen each day in `db/signals.ndjson` before the market can answer: hypothesis, chosen config, bar, position,
   horizon and the time written, in one append-only file with a hash chain (editing, removing or reordering any old
   row breaks `verify`). `score` appends the outcome once the horizon has passed, rebuilt from data that exists
   by then, and says `same: false` if the rebuilt decision differs from the frozen one. A «candidate» whose holdout
   was already opened gets its fresh out-of-sample data here. Rejected hypotheses are never frozen. No money and no
   recommendations: scenarios with levels only.
2. Before any screen work, the **terminal-organizer** agent reads the finding and decides where it lives
   (usually a row or a line in an existing panel, e.g. Brain › TRIANGLE or Machines), what it replaces, and its
   mnemonic. Nothing is added for its own sake; a finding that does not change a decision is not shown.
3. Then the normal checks in `CLAUDE.md` and an artifact update.

Rejected results stay in `findings/` so nobody re-tests them without counting the trials.

A run whose code had a bug that made the numbers meaningless can be voided with an appended registry line
`{"hid", "void_run", "reason"}`. Its trials still count in the DSR (so voiding never makes passing easier); only
its holdout opening is not held against the corrected code. Used once: H5's first run (see its finding).

## 6. Order of work

Funding crowding (H1) and liquidity (H2, H2b) first because their history is free. Then macro surprises against
`macro.fcst`, regime × trend, Polymarket against the 2y, GEX and liquidations once the recorder has months of
them. Machine learning (regularised linear → gradient boosting → neural nets, meta-labelling on surviving
signals) only after a simple version has passed the gate, and through the same gate.

## 7. Results so far (23 Dec 2026, `python -m sokoresearch status`)

Nothing has passed. Every line is out of sample, net of costs; details in `research/findings/<id>.md`.

| Id | Idea | OOS Sharpe | DSR | PBO | Boot p | Verdict |
|---|---|---|---|---|---|---|
| H1 | Funding crowding on perps, contrarian | -0.45 | 0.01 | — | 0.74 | rejected |
| H2 | Stablecoin issuance leads BTC | 0.55 | 0.36 | 0.53 | 0.056 | rejected (closest crypto one) |
| H2b | Spot ETF flows lead BTC | — | — | — | — | waits: `chain.json` holds one month |
| H3 | Drift after US macro surprises (2y, 10y, dollar) | -0.20 | 0.00 | 0.09 | 0.81 | rejected; the surprise proxy is right (release-day 2y move corr 0.21) but there is no drift after the close |
| H4 | GEX regime: momentum when short gamma, reversal when long | -0.63 | 0.00 | 0.48 | 0.96 | rejected as a trade; the vol claim holds (GEX z vs that day's range, rank corr -0.52, -0.26 after yesterday's range) |
| H5 | Energy roll yield as carry | 0.23 | 0.00 | 0.41 | 0.14 | rejected (one void run, see finding) |
| H6 | Extreme CFTC speculator positioning, contrarian | 0.18 | 0.29 | 0.09 | 0.14 | rejected |
| H7 | Trend across 20 ETFs vs same-risk long-only | 0.37 | 0.47 | 0.52 | 0.065 | rejected (closest overall) |
| H8 | Screener: relative momentum / low vol, 26 country and sector ETFs | -0.23 | 0.00 | 0.45 | 0.87 | rejected |
| H9 | Currency carry with OECD 3-month rates | 0.00 | 0.15 | 0.65 | 0.49 | rejected |
| HLW1 | Copy the top (or fade the bottom) Hyperliquid wallets of a random active sample on 4/12-week PnL, 1-24 h late, BTC-beta hedged (25 Dec) | 1.01 | 0.02 | 0.26 | 0.19 | rejected: ~3 months OOS, placebo p 0.21 (copying wallets ranked on another week earns almost as much) |
| HLW2 | Fade the crowd: perps the random sample is most net long, dollar neutral (25 Dec) | -0.44 | 0.05 | 0.24 | 0.58 | rejected |
| HB1 | BTC intraday reversal (lean against the last 4 or 24 h), Binance 1 h 2020-26, taker or maker with fills only on trade-through (25 Dec) | -0.16 | 0.00 | 0.03 | 0.65 | rejected: the scan's most stable lead (IC -0.04 to -0.06 with the next hour in every period) is worth Sharpe 0.14 even without costs; taker costs 106 % a year, maker fills come with adverse selection |
| HB2 | BTC intraday forecast model (ridge / gradient boosting on 21 hourly features, monthly refits), trade only if the forecast > 14 bp (25 Dec) | -1.48 | 0.00 | 0.34 | 0.99 | rejected: there is a gross edge (ridge 4 h: OOS IC 0.017, gross Sharpe 1.2, +9.8 bp per traded hour) but forecasts flip often and taker costs take ~90 % a year. A lower-turnover version may only be tested on data after 25 Dec 2026 |
| HB3 | BTC intraday rules from indicators: momentum (RSI > 70 + above session VWAP + MACD > 0), Bollinger reversion when ADX < 20, or both by ADX (25 Dec) | 0.37 | 0.26 | 0.00 | 0.23 | rejected; momentum rule net Sharpe 0.43 (2020-22), 0.56 (2023-24), -0.69 (2025-26): it worked and stopped. Bollinger reversion loses even before costs |
| HB4 | Capture BTC drift with vol sizing: EWMA vol target (24 h / 168 h), flat in the high-vol regime, or buy session dips below VWAP - 1.5 session sigma (25 Dec) | -0.85 | 0.00 | 0.08 | 0.91 | rejected: in BTC the high-vol hours are followed by rebounds, so cutting risk there gives up return (flat in high vol: -23 %/yr vs +12 % at the same exposure); session dips keep falling (-44 %/yr). Only the slow 168 h vol target edges buy and hold (Sharpe 0.31 vs 0.25, max DD -73 % vs -80 %), not significant |
| HB5 | NY session: BTC down more than 1.5 / 2 sigma from the 09:00 ET open by 10-13 ET, short to the 16:00 ET open (or symmetric) (25 Dec) | 0.02 | 0.15 | 0.79 | 0.50 | rejected: the walk-forward kept the symmetric version, whose long side died in 2025-26. Down-only 2 sigma: 273 trades, +13.5 bp net each, Sharpe 0.75 / -0.14 / 0.97 by period, placebo p 0.003; a down-only re-test needs data after 25 Dec 2026 |
| HB6 | The two BTC continuation rules (HB3 M_H8, HB5 down-only 2 sigma) unchanged on ETH, SOL, XRP, BNB, DOGE perps, 2020-26, fresh data (25 Dec) | -0.25 | 0.16 | 0.48 | 0.70 | rejected: they do not replicate. Momentum rule net Sharpe by coin 0.13 / -0.47 / -0.14 / -0.12 / 0.74; NY downside rule -0.15 / 0.03 / -0.37 / -0.46 / 0.22. On BTC they were most likely chance |
| HB7 | On-chain swing: BTC and ETH vs the 7 / 30-day change in coins held on exchanges (Coin Metrics), long-short or long-only, 2015-26 (25 Dec) | 0.20 | 0.29 | 0.82 | 0.30 | rejected, but the most consistent lead found: every config is positive against its exposure-matched benchmark in nearly every two-year period (L7 long-short 0.33 / -0.01 / 0.10 / 0.95 / 1.19), placebo p 0.003, independent of 30-day momentum. The walk-forward hopped between similar configs (PBO 0.82). Exchange labels are revised retroactively, so it must be confirmed on point-in-time flash data |
| HB8 | Time-series momentum on six Binance perps (BTC, ETH, SOL, XRP, BNB, DOGE), 30 / 90 days, long-short or long-flat, vol scaled, 2020-26 (25 Dec) | 1.21 | 0.88 | 0.03 | 0.024 | rejected by the DSR alone (0.88 < 0.95): the closest of all. Walk-forward always chose 30-day long-flat; subperiods 0.31 / 1.72 / 1.39, placebo p 0.003. Holdout (Dec 2025 - Nov 2026) not opened; a re-test needs data after 25 Dec 2026 |
| HB9 | BTC and ETH only while the US 2-year yield is not rising (20 / 60 days) (25 Dec) | 0.14 | 0.43 | 0.22 | 0.36 | rejected; last subperiod -0.88 |
| HB10 crypto GBM swing (train 2020-23, test 2024-26, 6 perps, 5-day) | rejected 25 Dec 2026: OOS Sharpe 1.41, DSR 0.84, PBO 0.53, boot p 0.10, placebo 0.07. In-sample Sharpe 2.9-3.6 vs OOS 1.2-1.3, same as plain 30-day trend (HB8 rule). OOS rank IC 0.067; mostly uses BTC 30 d, RSI, drawdown. |
| HB11 US equity ETF dip reversal (RSI2 < 5/10 above 200-day average, 12 ETFs, trade at opens) | rejected 25 Dec 2026: OOS Sharpe 0.31 (excess over exposure-matched hold), DSR 0.58, PBO 0.31, boot p 0.08, placebo 0.007. Real but small (~1.4 %/yr excess). |
| HB12 Treasury month-end (long TLT/IEF last 3 or 5 trading days, MOC) | rejected 25 Dec 2026 on the corrected run: OOS Sharpe 0.81, subperiods 0.85/0.77/0.81, boot p 0.001, placebo 0.003, NW t 3.3, but DSR 0.949 < 0.95 (8 trials incl. the voided buggy run) and PBO 0.47 (the four configs are near copies). Closest finding so far; holdout not opened. |
| **HB13 front-end Treasury trend (2-year, sign of past 6/12-month excess return, monthly)** | **passed 25 Dec 2026** (first to pass): OOS Sharpe 0.60, DSR 0.955, PBO 0.05, boot p 0.008, placebo 0.003, NW t 3.0, subperiods 0.89/−0.10/0.72, holdout (22 Dec 2025 → Dec 2026) Sharpe 0.92. Chosen L12 long/flat. Caveats: model returns rebuilt from FRED yields, not traded ZT prices; the pre-registration scan looked at ~15 signal×tenor pairs (slope, 3/12-month momentum, yield change on 2/5/10-year), which the DSR's 4 trials do not count. Caveat added 26 Dec 2026: the holdout Sharpe is net of the exposure-matched benchmark; in raw money HB13 lost in 2026 (about −1,134 € with 1 ZT, long while yields rose). Combined with the ZF month-end trade (corr 0.25) the best mix only lifts Sharpe 1.08 → 1.15 (2000-2025). |
| HB14 energy index roll (long C2 / short C1 on business days 1→5 or 3→6, WTI and WTI+RBOB, EIA 1990-2024) | rejected 25 Dec 2026: OOS Sharpe 0.50, DSR 0.88, PBO 0.30, boot p 0.017, placebo 0.003; subperiods 0.94/0.36/0.41. Real but small; EIA data stop in Apr 2024. |
| HB15 FX month-end hedge rebalancing (6-currency basket or EUR, sign of S&P MTD at day −4, last 2/3 days, FRED noon rates) | rejected 25 Dec 2026 at the holdout: research passed (OOS 0.75, DSR 0.99, PBO 0.28, boot 0.001, placebo 0.003) but holdout 2026 Sharpe −0.36. Holdout used: re-test only on data after Dec 2026. |
| HB16 euro government bond month-end (EXX6 / EXHF Xetra, last 2/3 days) | rejected 25 Dec 2026: OOS 0.43, DSR 0.46 (8 trials after a voided crash run), PBO 0.02, boot p 0.08; subperiod 2015-18 negative. |
| HB17 pension rebalancing at month end (SPY signed by −(SPY − TLT/IEF) MTD at day −4, last 2/3 days) | rejected 25 Dec 2026: OOS 0.45, DSR 0.73, PBO 0.60, boot p 0.035. |
| HB18 euro front-end trend (HB13 rule unchanged on ECB AAA 2-year, 2004-2026) | rejected 25 Dec 2026: OOS −0.02, DSR 0.13, PBO 0.94. HB13 does not replicate in the euro area (zero-rate years). |
| HB19 XGBoost timing of the month-end trade (5-year, 11-12 state features known at day −4, yearly retrain from 2000; long/flat or sign) | rejected 26 Dec 2026 on the placebo (p 0.23): OOS Sharpe 1.22 and DSR 1.00 come from the month-end effect itself, not from choosing months. Forecast vs outcome correlation −0.03 / −0.01 over 2000-2025; months it skipped did as well as months it traded. 2026 with the filter: −1,058 € (state) or −267 € (supply, long every month) vs −267 € unfiltered. |
| HB20 Nikkei dividend reinvestment (long the last cum-dividend day of Mar/Sep, short the ex day; pre-registered in findings/_edge_thinking_20261226.md) | rejected 26 Dec 2026 on PBO only: OOS Sharpe 0.83, DSR 1.00, PBO 0.32 (limit 0.30, 2 configs), boot p 0.004, placebo 0.007, subperiods 0.35/1.40/0.64. Both halves have the right sign (cum day +14 / +66 bp, ex day −13 / −44 bp in 2000-12 / 2013-25). Holdout not opened. Near miss: re-test unchanged after Mar and Sep 2027. Correction the same day: the Nikkei 225 is a price index, so the ex-day drop is mostly the dividend itself; futures do not fall with it. On CME Nikkei futures (NIY, NKD, 2004-2025) the cum-day leg holds (+38 / +62 bp NIY, +41 / +38 bp NKD) but the ex-day short does not (+15 / −57 and +13 / −5 bp). Only the long cum-day leg is tradable. The check also printed 2026 by mistake: both 2026 cum days lost (about −130 bp on futures), so a 2027 re-test must not count 2026 as an unseen holdout. |
| HB21 KOSPI December dividend buying (long the last cum-dividend day, or it and the 3 days before; theory-first, same family as HB20) | rejected 26 Dec 2026: OOS −0.01, DSR 0.29, PBO 0.62, placebo 0.84. Cum day −46 bp in 1997-2011 and −7 bp in 2012-2025: no Korean analogue of the Nikkei effect. |
| HB22 Japanese fiscal-period repatriation (long JPY from business day 10 or 15 to the end of March and September, 1990-2026) | rejected 26 Dec 2026: OOS −0.20, DSR 0.07, PBO 0.48, placebo 0.69. The "March yen" story leaves no trace in prices. |
| HB23 VIX settlement bias (long the expiring VX from the settle 1 or 2 days before to the final VRO settlement, Cboe CFE per-contract data 2013-2026) | rejected 26 Dec 2026: OOS −0.01, DSR 0.29, PBO 0.83, placebo 0.56. Final day −64 bp (hit 40 %) in 2013-19 and +41 bp mean but −29 bp median (hit 49 %) in 2020-25: the documented settlement push does not leave a tradable bias for a VX holder. |
| HB24 funding settlement hour (short BTC the hour before 00/08/16 UTC when the last funding is in its top quarter; optionally long the hour after) | rejected 26 Dec 2026: OOS −0.85 net of 4.5 bp taker cost. The gross effect has the right sign in both halves (−2.2 / −2.4 bp in that hour vs +0.6 / +0.8 bp an average hour) but is half a taker fee: true, not tradable at taker cost. |
| HB25 CME bitcoin expiry window (short BTC 15:00-16:00 London on the last Friday of the month) | rejected 26 Dec 2026: OOS 0.10, DSR 0.37, placebo 0.16. Window +15 bp in 2020-22 and −27 bp in 2023-25 (other Fridays −8 / −16 bp): no stable sign. |
| HB26 equity leads credit (sign of SPY's day-t return held in IEF-hedged HYG/LQD on t+1 or t+2) | rejected 26 Dec 2026: OOS −1.72. The lead was real in 2008-2015 (HYG: corr +0.11, gross Sharpe 0.69) and reversed in 2016-2025 (corr −0.08, gross −0.77): electronic bond trading and ETF liquidity closed the lag. |
| HB27 US leads the world (sign of last month's S&P 500 return held in EFA/EEM next month) | rejected 26 Dec 2026: OOS −0.19, DSR 0.04, PBO 0.59, placebo 0.49. |
| HB28 cointegrated pairs (8 economically linked ETF pairs, monthly OLS hedge ratio + Engle-Granger, 60-day z, entry 1.5/2.0, exit at 0) | rejected 26 Dec 2026: OOS −0.13, DSR 0.05, PBO 0.39, placebo 0.50. Worked gross in 2003-2014 (EWA/EWC +0.81, LQD/IEF +0.52, EWG/EWQ +0.39) and faded to about 0 after 2015, when the cointegration test rarely passes (time in market 0-12 %). GLD/SLV loses in both halves. |
| HB29 3-2-1 crack spread reversion (EIA NYMEX contract 2, roll-stitched, z vs 60/250 days) | rejected 26 Dec 2026: OOS −0.17, DSR 0.05, PBO 0.73. |
| HB30 gasoline vs heating oil spread reversion | rejected 26 Dec 2026: OOS 0.38 (z 2.0, 250 days), DSR 0.57, boot p 0.14, placebo 0.13; subperiods +0.15 / −0.26 / +0.75. Near miss; EIA data stop in Apr 2024, so a re-test needs another source of contract prices. |
| HB31 data-selected pairs (45 ETFs, monthly 252-day formation, distance or Engle-Granger top 5/20, |z|>2 to 0, closed at month end) | rejected 26 Dec 2026 on DSR only: best coint_5 OOS 0.40, DSR 0.72, PBO 0.01, boot p 0.035, placebo p 0.003; net Sharpe +0.44 in both 2004-2014 and 2015-2025 but only about +1.4 %/yr per unit of notional, 30 % of the time in market. Caveat: after the gate I printed 2026 for all four configs (coint_5 −1.21), so 2026 is not an unseen holdout any more; a re-test needs 2027 data. |
| HB32 leveraged-ETF rebalancing reversal (fade SPY/QQQ/IWM days with |r| > 1/2 σ, next day) | rejected 26 Dec 2026: OOS 0.27 (k 2, close-to-close), DSR 0.50, PBO 0.89, boot p 0.14. Raw sign holds in every 5-year block (next day after a >2σ up day −9 to −58 bp; after a >2σ down day +3 to +22 bp) but those days are so volatile that the Sharpe is low and unstable. |
| HB33 vol-target deleveraging (SPY 5d/60d realised vol ratio > 1.5 short, < 0.7 long, 5/10 days) | rejected 26 Dec 2026: OOS 0.02, placebo 0.58. After a vol jump SPY's next 5 days are below normal (−7/−14 bp vs +23/+35) but mostly positive anyway: shorting loses the equity premium. |
| Lead-lag scan 26 Dec 2026 (45 ETFs + BTC, lags 1/2/3/5 days, 8,100 tests, BH on 2004-2014 then p < 0.01 in 2015-2025, 2026 not looked at) | 649 pairs pass, 98 % at lag 1 and 83 % negative: one common factor, the next-day reversal of the equity market. Cross-asset leads beyond it: energy and equities lead TIPS (HB34), equities lead Treasuries (HB35), equities lead the yen (unstable). |
| HB34 oil leads TIPS breakevens (TIP minus IEF beta on t+1 in the sign of XLE/USO on t) | rejected 26 Dec 2026 on DSR only: best XLE with |r| > 1σ OOS 0.47, subperiods 0.31/0.44/0.66, PBO 0.0005, boot p 0.040, DSR 0.67. Gross Sharpe 1.2-1.5 in both decades; 1.5 bp per change takes most of it (net +1.8 %/yr and +1.4 %/yr on a 3.7 %-vol spread). Holdout 2026 unopened: re-test on 2027 data. |
| HB35 stocks lead Treasuries (IEF/TLT on t+1 in the sign of SPY on t) | rejected 26 Dec 2026: OOS 0.28, DSR 0.58, PBO 0.61, boot p 0.11. |
| HB36 equity next-day reversal (fade SPY / 30-ETF basket, every day or > 1σ) | rejected 26 Dec 2026: OOS 0.10, DSR 0.25, PBO 0.77. The reversal pays in crashes (2008 +37-47 %, 2020 +29 %, 2009 +20 %) and loses in calm trending years (2022-2024 −6 to −14 %); without 2008 and 2020 the Sharpe is 0.02-0.22. It behaves like a long-volatility crisis trade, not a steady edge. |
| Weekly lead-lag scan 26 Dec 2026 (45 ETFs, weekly returns, lags 1/2/4 weeks, 5,940 tests, BH 2004-2014 then p < 0.01 2015-2025) | nothing passes. |
| Crypto hourly lead-lag 26 Dec 2026 (BTC, ETH, BNB, SOL, XRP, DOGE on Binance, lags 1-3 h, 2020-22 vs 2023-25) | BTC does not lead alts: lag-1 correlations are −0.01 to −0.03 (slight reversal); after a > 2σ BTC hour the next alt hour moves −12 to +1 bp, below the 4.5 bp taker fee. Not registered. |
| HB37 Treasury auction cycle (short 5 days before 10y/30y auctions, long 3 days after; FRED CMT 1990-2026) | rejected 26 Dec 2026: OOS 0.22, DSR 0.49, PBO 0.68, subperiods 0.82/−0.31/0.01. The post-auction rally (10y −3.5 bp in 1990-2007, −2.3 in 2008-16) is gone since 2017 (+0.2); the pre-auction rise holds only in the 30y (+2.5 bp in 2017-25). Caveat: the auction file has about 6 ten-year auctions a year, so some reopenings are missing. |
| HB38 oil predicts stocks (Driesprong et al. 2008; S&P next month against last month's WTI change) | rejected 26 Dec 2026: OOS 0.08, DSR 0.25, boot p 0.34, placebo 0.27. |
| HB39 copper/gold leads the 10y yield (short duration next month after the ratio rose) | rejected 26 Dec 2026: OOS 0.15 (3-month lookback), subperiods 0.43/0.52/−0.33, DSR 0.32, placebo 0.10. Worked to about 2019, lost since. |
| HB40 credit leads stocks (S&P next month against last month's Baa−10y change; FRED BAA10Y fetched to research-hist/fred_extra.parquet) | rejected 26 Dec 2026: OOS 0.08, DSR 0.26, PBO 0.55. |
| HB41 core PCE minus 5y breakeven gap → 2y next month (owner's idea; PCE current vintage, known with a 2-month lag) | rejected 26 Dec 2026: best 3-month change in the gap OOS 0.65, boot p 0.017, but DSR 0.91, PBO 0.53, placebo 0.056 and subperiods −0.01/−0.12/+1.36. Works only in the 2021-25 inflation regime (corr of gap with next-month Δ2y +0.26, of its change +0.31); in 2004-09 it was −0.26 (2008: inflation high, Fed cut). A regime-conditioned version would be a new variant: register it and test on 2027+ data. Reading in Nov 2026: core PCE 3.13 %, 5y BE 2.17 %, gap +0.96 (z 2.2). |
| HB42 curve slope predicts 2y/5y excess returns (Fama-Bliss timing: long when slope z > 0) | rejected 26 Dec 2026: OOS 0.18 (5y long/flat), subperiods 0.33/0.34/−0.13, PBO 0.07, boot p 0.17, placebo 0.23. The timing adds little beyond holding duration on average. |
| HB43 breakeven vs oil residual reversion (TIP−IEF against the z of T5YIE's residual on log WTI) | rejected 26 Dec 2026: OOS −0.20, PBO 0.72. Deviations of breakevens from oil persist rather than revert at a 1-4 week horizon. |
| Forced-flow ideas memo 26 Dec 2026 (`research/findings/_forced_flow_ideas_20261226.md`): ideas scored on forced / narrow / awkward for big players / data before any look; top 3 tested as HB44-HB46. | |
| HB44 TIPS month-end extension hedged with nominals (TIP−IEF beta, FRED breakeven return; last 3/5 days) | rejected 26 Dec 2026: OOS −0.15, subperiods 0.09/−0.22/−0.31. TIPS do not beat nominals at month end. |
| HB45 muni summer reinvestment (VWITX/MUB hedged with IEF in Jun-Jul, and Dec-Jan) | rejected 26 Dec 2026: OOS 0.53 (VWITX Jun-Jul + Dec-Jan), boot p 0.054, placebo 0.25; the VWITX figure is also inflated by the month-end dividend artifact below. |
| HB46 muni month-end extension hedged (VWITX/MUB, last 3/5 days) | **gate passed on a data artifact, not promoted.** VWITX OOS 2.06, holdout 2.45, but Vanguard bond funds accrue income daily and Yahoo books the whole month's dividend (about 28 bp) on the last trading day: unhedged VWITX earns +10 bp/day on the last 3 days vs −0.1 bp otherwise. The tradable ETF MUB earns +0.5 bp/day hedged (2017-2025: −0.5 bp a month). Lesson: never test mutual-fund NAVs with Yahoo adjusted closes around distribution dates. Trials still count. |
| HB47 Japanese ETF July distribution selling (short ^N225 from 5/10 days before the 8 July accounting date to 8 or 10 July, 2011-2025; flows memo flow 3) | rejected 26 Dec 2026: OOS 0.09, DSR 0.22, boot p 0.42, placebo 0.060. Looked at after the gate (so only for a 2027 pre-registration, not evidence): the 5-day run-up is noise (mean −31 bp), but the selling day itself (last trading day ≤ 8 July) fell in 11 of 15 years (mean −61 bp) and the 3 days after 10 July rose in 11 of 15 (mean +108 bp vs +13 bp normal). Frozen as a rule to paper-trade in July 2027: short the close before D1 to the close of D1, long from the close of D2 for 3 days. |
| HB48 VIX ETP close rebalancing (fade the day's move of a 1M constant-maturity VX blend or the 2nd contract next day; flows memo flow 5) | rejected 26 Dec 2026: OOS −0.19, subperiods −0.33/−0.07/−0.20, placebo 0.10. No stable next-day reversal: after a >1σ rise the next day is −13, +7, −39 bp in 2013-17, 2018-21, 2022-25 against −37, +3, −6 bp on normal days; gross Sharpe of fading every day 0.18 against 11.5 bp/day of costs (half a tick). The forced buying is absorbed before the settlement. |
| HB49 FOMC window (Hillenbrand: long 10y/30y duration only on days t-1, t, t+1 or t, t+1 around scheduled meetings; FRED 1990-2026; dates in research-hist/fomc_scheduled.csv) | rejected 26 Dec 2026 on DSR only: best 30y window A OOS 0.54, subperiods 0.52/0.21/0.92, PBO 0.15, boot p 0.010, placebo passed, DSR 0.93. The 10y yield fell in FOMC windows in every era: −106 bp (1990s), −94 (2000-07), −171 (2008-15), −110 (2016-21) and −118 bp in 2022-25 while it rose +384 bp on all other days. Strongest macro bond result of the search. 2026 holdout sealed; forward one-shot test on the 16 meetings of 2026-2027 pre-registered in `research/findings/HB49_preregistered_validation.md`. |
| HB50 post-FOMC give-back, short only (short 2y/10y on day 3, or days 3-4, after scheduled meetings; found in an FOMC-cycle scan where only day 3 agreed across 1990-2007 and 2008-2025) | rejected 26 Dec 2026 on DSR only: best 10y days 3-4 OOS 0.39, subperiods 0.38/0.11/0.59, PBO 0.09, boot p 0.038, placebo passed, DSR 0.78. For a directional short book, stepping aside in the FOMC window (days −1..+1) improved the 10y short by 0.9-2.4 %/yr in every era 1990-2025 (2022-25: +5.3 → +7.7 %/yr). 2026 sealed; add to the 2026-27 one-shot test with HB49. |
| HB51 macro announcement premium (Jones-Lamont-Lumsdaine: long 5y/10y only on payroll / CPI release days, ALFRED vintage dates 1999-2026) | rejected 26 Dec 2026: OOS −0.38, all subperiods negative. No premium on release days in this sample. |
| HB52 ECB window (long euro AAA 5y/10y around ECB meetings; dates in research-hist/ecb_meetings.csv) | rejected 26 Dec 2026: OOS −0.52, PBO 0.92. Euro yields rise on ECB decision days (+0.41 bp per meeting vs −0.02 normal). |
| HB53 FOMC window in Bunds (euro AAA 5y/10y around FOMC meetings) | rejected 26 Dec 2026: OOS 0.18, subperiods −0.29/−0.51/+0.62, PBO 0.74. |
| HB54 FOMC minutes day (long 10y/30y on minutes day, meeting + 21 days, 2005-2026) | rejected 26 Dec 2026: OOS −0.31, PBO 0.92. |
| Reading of HB49-HB54 | The window effect is specific to the FOMC decision in US Treasuries: it does not appear around macro releases, ECB meetings, in Bunds, or on minutes days. This is consistent with Hillenbrand's Fed-specific mechanism, but it also means there is no family of similar effects to diversify with; HB49 stands or falls on its 2026-27 forward test. |
| HB55 GDPNow momentum → rates (duration against the sign of the 10/20-day change in the Atlanta Fed nowcast; real-time archive 2014-2026 saved to research-hist/gdpnow_archive.parquet) | rejected 26 Dec 2026: OOS −0.43, all subperiods negative. No relation at 10-day horizons: Spearman of the GDPNow change with the 2y change is 0.01 in the same window and −0.05 for the next (2020 left out). |
| HB56 inflation carry (TIP−IEF in the sign of core CPI 3m/6m momentum, first prints, minus 5y breakeven) | rejected 26 Dec 2026: OOS −0.02, placebo 0.49. Monthly 2004-2025: breakeven and core CPI momentum correlate 0.43 in level; the breakeven change leads next month's CPI momentum change (+0.13) and does not follow it (−0.13): the market is ahead of CPI, not behind. |
| HB57 FOMC window hedged with Bunds (long US 10y/30y, short euro AAA 10y, DV01-matched, windows t-1..t+1 or t..t+1, 2004-2026) | rejected 26 Dec 2026: OOS 0.15, boot p 0.30, first subperiod −0.33. The hedge removes the premium together with the noise: euro yields share the FOMC-day fall. |
| HB58 FOMC window sized by the MOVE index at t-2 (continuous or 1.5/0.5 above/below its 252-day median; 10y, 30y; 2003-2026) | rejected 26 Dec 2026: OOS 0.57 (flat HB49 0.54), boot p 0.026, but DSR 0.84 and PBO 0.67, first subperiod −0.18. Higher uncertainty gives a larger window move (−2.9 vs −2.0 bp) but also a noisier one, so sizing does not raise the Sharpe reliably. |
| Reading of the FOMC cycle (10y daily changes around 295 scheduled meetings, 1990-2025, descriptive) | Days t-5..t-2: yields rise since 2003 (+1.5 bp with MOVE below median, +2.8 bp above; 2022-25 +5.5 bp), the opposite before 2003. Days t-1..t+1: −1.7 bp per meeting on average (−2.0 / −2.9 by MOVE), 59 % of windows positive for a long, median ≈ mean, so a steady shift rather than a few big days. Day t+3: +0.85 bp give-back. Pre-meeting loading is not tested: seen first, and its sign changed by era. HB49 + HB50 as one cycle book: Sharpe 0.57 1990-2025, positive in all five eras, frozen as secondary line 3 for the 2026-2027 one-shot test. |
| HB49 validation report with futures (26 Dec 2026; research/checks/fomc_cycle_pdf, PDF in project files swing-backtest/Estrategia_ventana_FOMC_bonos.pdf) | ZB, long from the settlement of t-2 to t+1, IBKR costs (34.73 $ round trip), 2000-2025: Sharpe 0.52, +2,113 EUR/yr per contract, max drawdown −13,383 EUR (2012-2019 under water). Calendar placebo p 0.002, bootstrap 90 % 0.19-0.84, anchored walk-forward picks 30y window A in 27 of 27 years, re-optimising the window each year is worse (WFE 0.61, OOS 0.34). Same Sharpe on ZF, ZN, UB. 2026 opened early by Pau: frozen 30y yield test passes narrowly (−3 bp in windows vs +0.27 bp/day elsewhere), ZB −728 EUR. Still not validated (DSR 0.93); clean test = 7 policy meetings of 2027. |
| Month-end and FOMC window with the UCITS 20+yr Treasury ETFs in IBKR (DTLA USD acc, DTLE EUR-hedged dist; 26 Dec 2026; research/checks/fomc_cycle_pdf/etf_ucits.py, PDF swing-backtest/Estrategias_bonos_DTLA_DTLE_IBKR.pdf) | 50,000 EUR unlevered, IBKR 0.05 % + 1.5 EUR per order + 5 bp half spread (≈105 EUR per trade). 2017/18-2025: month-end DTLA +976 EUR/yr (Sharpe 0.41), DTLE +852 (0.37) vs 2 ZF +2,993 (1.24); FOMC window DTLA +1,420 (0.57, 0.47 without the EUR/USD effect), DTLE +678 (0.28) vs 1 ZB +3,453 (0.80). Both together: DTLA +2,417 (0.65), DTLE +1,541 (0.44) vs 2 ZF + 1 ZB +6,514 (1.21). 2026: month-end lost with the 20+yr ETFs (DTLE −3,965) while ZF was flat. London closes before the US index buying and before the Fed decision. |
| HB59 index-extension size (overlay ±0.5 on the month-end window by new issuance x (duration − 6) per average monthly issuance, Treasury Fiscal Data auctions; 5y/10y, terciles or median; 1990-2025) | rejected 26 Dec 2026: OOS 0.34, subperiods 0.08/0.49/0.55, boot p 0.041, placebo 0.043, but DSR 0.70 and PBO 0.59. Months that add more duration to the index (refunding months) do give larger month-end gains, too weakly to trade alone. Proxy amended before the run (first version measured new DV01, not index extension). |
| HB60 foreign official selling (duration signed by the 4-week change in Fed custody holdings for foreign official accounts, WMTSECL1, 2007-2025; weekly sign or extremes held 4 weeks) | rejected 26 Dec 2026: OOS 0.27, subperiods 0.32/0.31/0.23, boot p 0.19, placebo 0.056, DSR 0.44. Right sign in every period, too small. |
| Spill-over scan of the two Treasury flows to 26 other assets (26 Dec 2026, descriptive, no trials; ETF adjusted closes, bp/day in window minus other days, discovery to 2018 vs confirmation 2019-2025) | Month-end (last 3 days): only Treasuries hold in both (TLT +12.8/+13.6, IEF +6.6/+9.0). LQD moves only through its rate part (hedged with IEF +1.2/−1.7); TIPS hedged +3.1/−0.5; equities, REITs, EM and commodities were positive before 2019 and turned negative after (EEM +13.8/−11.4, DBC +10.9/−15.7, USO +28/−23). FOMC window (t-1..t+1): Treasuries hold (TLT +8.0/+18.4); the S&P 500 pre-FOMC drift faded (+11.3/−2.9); LQD (+1.2/+13.6) and the yen (−2.4/+11.7) only recently. No lead passes the discovery/confirmation screen, so nothing was registered. |
| Calendar scan of 54 less liquid assets (26 Dec 2026; research/checks/illiquid_scan/scan.py): 31 small-country, EM small-cap and micro-cap ETFs, minor commodity ETFs and futures (oats, rice, orange juice, coffee, sugar, cotton, hogs, cattle, palladium, platinum, uranium, rare earths) x 22 windows (turn of month, month-end, first days, pre-holiday, Monday, Friday, option-expiry week, January, December, quarter-end, 12 months) = 1,188 tests, BH-FDR plus same sign and t > 1.5 in both halves | 5 survive: turn of month in Philippines (EPHE, first 3 days +28.9 bp/day) and EM small caps (EWX, TOM +20.4), sugar futures in March (−36 bp/day). Pooled to avoid picking winners, the turn of month in the 17 EM/small-country ETFs was +24 bp/day in 1996-2010, +5 in 2011-2018 and +9 in 2019-2025: it faded. Other repeats: the day before US holidays (+20-25 bp in every basket 2019-2025, weak 2011-2018) and Mondays in EM ETFs (−9 to −17 bp in all three periods), with no forced payer. |
| HB61 turn of the month in small markets (equal-weight 17 EM/small-country ETFs, or 21 with small caps; TOM or first 3 days; 10 bp cost) | rejected 26 Dec 2026: OOS 0.15, subperiods 0.40/−0.32/0.19, DSR 0.34, PBO 0.39, boot p 0.23 (placebo 0.003: the timing is real, the size after costs is not). |
| Factor (R²) scan of thin futures, theory first (`research/checks/r2_thin/scan.py`; oats, rough rice, orange juice, Class III milk, feeder cattle; lean hogs, KC wheat and the liquid grains as controls; 2001-2012 vs 2013-2025, 2026 not looked at) | 26 Dec 2026: contemporaneous R² oats 0.32→0.12 (decoupled from corn), feeder cattle 0.37/0.43, rice 0.07/0.03, milk and orange juice ≈ 0. Slow diffusion from the liquid factors shows only in the overnight gap (stale settlement, not tradable). Level anchors flip sign. The residual's next-session continuation grows with thinness (oats b 0.13-0.17, t 3.9/5.7; liquid grains ≈ 0) and survives an entry at the session's average price. |
| HB62 thin futures residual continuation (ZO ZR OJ DC GF, sign of the residual z > k, open→settle of the next session, k 1/1.5/2, assumed spreads 1.5-3 ticks) | rejected 26 Dec 2026: OOS 0.22, subperiods 0.42/0.07/0.20, DSR 0.49, PBO 0.64, boot p 0.19, placebo 0.003. The effect is real and as theory says, but the spread takes it: net per trade oats +11/+22 bp, rice −0/+15, orange juice +10/−3, milk −20, feeder cattle ≈ 0; Sharpe < 0 at 2× costs. Settling it needs real fills (quote data or paper trades), not more backtests. |
| Simple structural scan of VIX ETPs (`research/checks/vol_etp_scan/scan.py`; VIXY, SVXY, UVXY; overnight vs session, the morning after a VIX jump, weekends and holidays, VVIX z; 2011-2018 vs 2019-2025, 2026 not looked at) | 26 Dec 2026, no hypothesis registered: only the known decay holds in both halves (VIXY −12 bp overnight and −15 bp in the session per day, the premium already tested in H27 and H33-H40). The morning after a jump flips sign; the day before a holiday is +56 bp for SVXY (t 3.6) in 2019-25 but −16 bp in 2011-18; VVIX z −39/−48 bp over 5 days for VIXY (t ≈ −0.8). |
| VIX ETP mechanics (`research/checks/vol_etp_scan/twins.py`, `cycle.py`, `drag.py`; 2011-18 vs 2019-25, 2026 not looked at) | 26 Dec 2026. Twins on the same index (UVXY vs 1.5×VIXY, SVXY vs −0.5×VIXY, SVIX vs 2×SVXY, VXX): the closing gap reverses hard (UVXY/VIXY b −0.45, t −12 in 2019-25; +40 bp per >1.5σ signal) but all of it by the next open; open→close and the next close ≈ 0, so only the closing auction itself could take it. Cycles: the week before SPX expiry the VIX fell −59/−68 bp a day in 1990-2010/2011-18 and rose +57 in 2019-25 (flipped); 3 days before VIX expiry SVXY +31 bp (t 2.1) then +12 (t 0.7); last 3 days of the month the VIX rises in every era but t ≈ 1. VIXY variance ratio 0.7-0.9 at 5-21 days in both halves (mean reversion). |
| HB63 UVXY drag static pair (short 1 $ UVXY, long L $ VIXY, rebalanced every 5/10/21 days; borrow 6.3 %/yr, 4 bp traded) | rejected 26 Dec 2026: OOS 0.23, subperiods 0.26/0.39/0.23, DSR 0.41, PBO 0.11, boot p 0.15, max DD −45 % per 1 $ short. Gross full-sample Sharpe 0.51/0.60/0.24; at 2× borrow and costs ≈ 0 or below. The drag is real and positive in every subperiod, but the borrow fee is about its price. |

Reading: the textbook premia (trend, carry, momentum, positioning) are weak or gone in liquid ETFs and futures
since 2000 once costs, out-of-sample selection and every trial are counted. H2 and H7 are the only ones near the
line; re-testing them needs data newer than their runs, and every new variant counts as a trial.

Hyperliquid wallets (25 Dec, `research/findings/_hl_wallets_study.md`): in a random sample of active wallets past PnL
does not predict future PnL (rank correlation about 0). Fast takers' edge (+5 bp) is spent within 5 minutes and market makers
earn the spread, so neither can be copied. Swing traders' positions are slow enough to copy, but picking them on
past PnL did not beat the placebo. The fills must be stored as they arrive (the API keeps the last 10,000 per wallet)
before HLW1 can be re-tested on new data.
