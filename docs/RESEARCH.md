# Research: database and the edge workflow

The terminal collects a lot of data. This is how it is kept over time and how an idea becomes, or does not
become, part of the terminal. The rule: **only a result that passes the gate is integrated, and the
terminal-organizer decides where it goes.** Not investment advice.

## 0. The workflow (Pau, 24 Dec: «data first, relationships, then strategies»)

Taken from Quant Guild's "How to Quant Trade in 3 Minutes" and kept as the standard order of work:

1. **Look at the data for relationships** before having a strategy: `python -m sokoresearch explore` scans every
   feature × target × horizon (weekly bars, point in time, discovery to 2018, confirmation 2019 on, re-estimated
   regression, OOS R² against the historical mean, BH over every pair) → `research/findings/_explore_scan.md`.
   The scan itself is logged in the trial registry (`_explore_scan`, number of pairs).
2. **Specify and parameterise a model of the expected value** for a relationship that holds in both samples and
   has a payer (who loses, and why). Write it in `research/hypotheses/<id>.toml` before testing.
3. **Trade the gap between price and expectation** as a fixed rule, and send it through the gate (§3-4).
4. **Watch for structural breaks and re-estimate.** Every relationship carries its IC by thirds, over the last
   3 years and the date of the largest slope change; a model in the live register is re-checked by `explore` on
   each run. A relationship whose last-3-year sign flipped is not traded until it is re-tested on new data.

What it showed on day one: of 1,783 pairs, 3 pass BH on discovery and none holds in confirmation; 18 are
consistent at |t| ≥ 2 (about 12 expected by chance). The best lead, dollar → BTC, became H28 (§7).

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
  Since v51 (crypto): every Hyperliquid perp ever listed, delisted ones included, daily from listing (`hl_daily`);
  hourly Hyperliquid funding for every coin while it was in the point-in-time top 30 by volume (`hl_funding_all`,
  133 coins); and the Binance BTCUSDT perp from the public dump data.binance.vision (the API answers 451 from US
  clouds): 1 h klines with taker buy volume and funding since 2020 (`binance_btc_1h`) and open interest, last
  5-minute sample of each hour, since Sep 2020 (`binance_btc_oi`). Copies sit in the project's `research-hist/`.
  Yahoo BTC-USD 1 h (`yahoo_btc_1h`) reports zero volume in half of the hours: do not use its volume.
  For H10 (v51): ALFRED vintages of headline and food CPI since 2008 and ADP since its 2022 relaunch (`alfred_more`),
  weekly gasoline and claims with their publication lag (`fred_weekly`), and every closed Polymarket market on US CPI,
  core CPI, payrolls and unemployment with its resolution and 12-hour price history (`polymarket_macro`, 820
  markets since March 2024; gamma-api, data-api v2; the old CLOB price endpoint is retired).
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

## 7. Results so far (24 Dec 2026, `python -m sokoresearch status`)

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
| H10 | Sokovia release forecasts vs Polymarket US macro buckets, $200 quarter Kelly | -0.51 | 0.04 | 0.49 | 0.81 | rejected; the market's prices are better calibrated (Brier 0.093 vs Sokovia 0.110, CPI worst). Payrolls and unemployment made money, CPI lost it: a labour-only variant chosen after seeing this needs new releases (2027+) to be tested |
| H11 | H10 recalibrated (last 24 errors) and pooled with the price | -0.25 | 0.09 | 0.26 | 0.68 | rejected; the pool puts only 10-15 % weight on Sokovia |
| H12 | CPI m/m vs y/y markets priced off each other | -2.14 | 0.00 | 0.53 | 1.00 | rejected |
| H13 | Bucket prices not summing to 100 % (arbitrage) | 1.85 | 1.00 | 0.00 | 0.004 | rejected: the pass is the bid-ask spread in last-trade prices; live books show no executable arbitrage, holdout too short |
| H14 | Long-shot buckets overpriced, buy No | -1.30 | 0.00 | 0.97 | 0.98 | rejected; prices under 15 % are well calibrated (1.3 % priced, 1.5 % won) |
| H15 | Fed funds futures (ZQ front month) vs Polymarket FOMC buckets | 0.86 | 0.76 | — | 1.00 | rejected: 14 usable meetings, 3 bets; futures slightly better calibrated (Brier 0.0084 vs 0.0098), a diagnostic only |
| H16 | Favourite underpriced the day before, on 821 never-used buckets (non-US central banks, non-US inflation and GDP) | -0.16 | 0.25 | 0.03 | 0.63 | rejected: the H10 hint did not replicate, buckets at 0.60-0.75 won 45 % |
| H17 | Trade the price move (momentum or reversal over 12 h), never hold through the release | -2.00 | 0.00 | 0.00 | 0.98 | rejected: momentum loses gross; reversal earns 1.2-1.9 cents gross, the bid-ask bounce, less than a 2-cent round trip |
| H18 | BTC / ETH above their 20-200 day average, else flat, vs same-exposure holding (2015+) | 0.24 | 0.20 | 0.64 | 0.26 | rejected as timing skill; it does cut risk (raw net Sharpe 1.1-1.4 vs 0.95 buy and hold), placebo p 0.003 |
| H19 | Cross-sectional momentum, point-in-time top 30 Hyperliquid perps, 6 long / 6 short (2023+) | 0.45 | 0.23 | 0.35 | 0.28 | rejected, but the closest crypto one: placebo p 0.007, last two subperiods 1.3-1.4, first -1.3; 3.5 years is too short to tell |
| H20 | Funding carry across the same perps: short the highest funding, long the lowest | -0.13 | 0.07 | 0.56 | 0.53 | rejected: funding pays ~0.3-0.4 a year, the crowded coins' price moves take 0.45-0.9 back (it is anti-momentum) |
| H21 | BTC toward liquidation magnets, volume model of the Charts heatmap (Binance 1 h, 2020+) | -0.29 | 0.01 | 0.11 | 0.71 | rejected: the magnet runs the other way |
| H21b | Same with the open-interest model (Binance OI, Sep 2020+) | 0.13 | 0.02 | 0.11 | 0.40 | rejected: same sign as H21 |
| H22 | GEX decides the S&P opening gap: fade if long gamma, follow if short (edge board, `docs/edge-board/`) | -0.39 | 0.00 | 0.82 | 0.88 | rejected on SPY. A first run on ^GSPC nearly passed (0.80, DSR 0.92) but was the stale official open of the cash index: voided |
| H23 | Forecast test: GEX + OpEx + fragility added to HAR + VIX for 5-day SPY variance (QLIKE) | — | — | — | DM p 0.47 | rejected: +0.16 % QLIKE in 2018+, the VIX already holds it; vol-forecast line closed |
| H24 | Term-premium-driven 10y shock → half S&P exposure 20 days (Morgan Stanley framework, sell-side papers) | 0.11 | 0.49 | 0.17 | 0.25 | rejected: right sign in all three subperiods, too small (64 / 29 episodes since 1993) |
| H25 | Same-calendar-month seasonality, 45 ETFs long-short (Pictet; Heston-Sadka) | 0.01 | 0.15 | 0.38 | 0.48 | rejected: no spread out of sample; not momentum in disguise (corr −0.09) |
| H26 | Copper/gold 3-6m momentum → short/long IEF, vs IEF's own trend (Simon White) | 0.01 | 0.31 | 0.42 | 0.46 | rejected: adds nothing to the bond's own trend |
| H27 | Variance risk premium timed by a re-estimated VIX → realised-vol regression, VIX-curve break filter (Quant Guild video) | 0.10 | 0.08 | 0.87 | 0.31 | rejected as timing: the premium is real (VIX above next-month realised vol 86 % of days since 1990, +4.1 vol points; var-swap carry Sharpe 1.17) but the model says «sell» 97-100 % of days, so it is always-short (SVXY-equivalent Sharpe 0.54, max drawdown -98 %). Re-estimating (expanding, rolling) did no better than a model fixed on 1990-2010; only the VIX ≥ VIX3M filter helps a little (+0.2 Sharpe, not significant) |
| H28 | BTC only when the dollar weakened over 13 weeks (first lead of the relationship scan, §0) | 0.84 | 0.94 | 0.21 | 0.032 | rejected by the DSR alone (0.94 < 0.95): the closest of all, placebo p 0.003, 3 of 3 subperiods positive. Raw: Sharpe 0.9-1.1 at 34-62 % exposure, max drawdown -66 to -79 % vs buy and hold 1.22 / -88 %. It came out of a 1,783-pair scan, so the DSR's 4 trials flatter it; re-test on 2027 data only |
| F1-F7 | Relationship family 19 (four thinkers, fixed before the test; `findings/_relations_19.md`) | — | — | — | — | **3 valid**: F1 VIX adds to HAR for 5-day variance (control, −20 % QLIKE both halves), F2 stock-bond correlation persists (MSE −17 % / −39 %), F3 CPI and payroll days carry 1.7x / 2.7x the 2y variance. F4-F7 not valid; F7 (energy index roll) was strong to 2018 and faded after |
| H29 | 60/40 bond leg only while SPY/IEF correlation is below a threshold (strategy from F2) | -0.32 | 0.01 | 0.65 | 0.93 | rejected: the correlation is predictable, the bond leg's return is not (2022: −14 % vs −16 % static) |
| H30 | Fade each ETF's residual against six tradable factors (attribution map `findings/_attribution.md`), daily | -0.91 | 0.00 | 0.17 | 1.00 | rejected: the reversal is real gross (+5 % a year, placebo p 0.003) but two-leg costs take 11-17 % |
| H31 | H30 rebalanced weekly (child, written after H30) | -0.35 | 0.05 | 0.15 | 0.89 | rejected: the reversal is gone within the week (gross +2 % / −4 %) |
| H32 | Volatility-managed SPY: exposure = target / forecast variance (F1 model or VIX²), weekly | -0.00 | 0.14 | 0.66 | 0.48 | rejected as timing (as Cederburg et al. 2020 found): VIX-only sizing keeps SPY's Sharpe (0.64) with lower vol (13 % vs 19 %) and drawdown (−42 % vs −55 %), but adds no return per unit of exposure |
| H33 | SVXY premium, vol-targeted (20 / 35 %), flat when VIX ≥ VIX3M, absolute benchmark (Pau) | 0.38 | 0.52 | 0.31 | 0.145 | rejected, but the best-behaved premium strategy so far: tv35 + curve exit 19.6 %/yr, Sharpe 0.61, max DD −39 % (Feb 2018 −8 %, Mar 2020 −13 %) vs SVXY held 29.9 %/yr, max DD −95 % (Feb 2018 −90 %). 14 years of a crash-prone premium are not enough to prove it; candidate for a paper log |
| H34 | H33 + exit when a 2-state Markov model on the VIX (refit each January) says P(high vol tomorrow) > 0.5 / 0.3 (Pau) | -0.01 | 0.14 | 0.25 | 0.51 | rejected: the high state (VIX ≈ 24 vs 14) covers 40 % of days, which is where the premium is richest; returns fall to 0-4 %/yr and the tails do not shrink (worst week −20.9 %, the same jump-from-calm week as H33). The curve exit is the better break detector |
| H35 | Short-vol premium in spot ETFs only: SVXY (curve exit) alone or with IEF+GLD by inverse vol, vol target 10/15 %, no leverage (Pau) | 0.29 | 0.42 | 0.70 | 0.19 | rejected; full sample SVXY tv10 6.3 %/yr max DD −18 %, SVXY+IEF+GLD 4.9 %/yr max DD −16 %, worst week −4.3 % (IEF+GLD alone 2.9 %, DD −21 %). The small drawdown is reachable; the edge is not proven |
| H36 | Spot VIX ETP term spread: SVXY + VIXM (h 0.5 / 1.0), vol target 15 %, curve exit on/off (Pau; backfill `yahoo_vix_etp`: VIXY, VIXM, UVXY, SVIX, VXZ, ^VIX6M) | 0.41 | 0.55 | 0.58 | 0.13 | rejected; placebo p 0.047 (the curve exit carries information). Full sample h50 + curve 8.4 %/yr, max DD −20 %, worst week −9 %: about the same as SVXY alone at a 10 % vol target (H35), so VIXM adds little beyond sizing. VIXY −50 %/yr, UVXY −79 %/yr, VIXM −18 %/yr held |
| H37 | The video's VRP rule traded with SVXY: hold when VIX − HAR forecast of 21-day realised vol > 0 / 3 / 6 points, full or 35 % vol target (Pau) | 0.02 | 0.06 | 0.78 | 0.52 | rejected (first run void: HAR refit bug). The gap is widest when the VIX has just jumped, so the rule was in on 5 Feb 2018 (−83 %): the premium measure says «sell» right before the crash. Only thr6 + tv35 keeps max DD at −28 % (4.8 %/yr) |
| H38 | SVXY held + 0.5 / 1 % of equity a month in 75-day OTM VIX calls (K 1.3x / 1.8x forward), MODEL prices (Black-76 on VIX/VIX3M forward, VVIX vol + skew, 5 % spread a side) (Pau) | 0.09 | 0.22 | 0.35 | 0.46 | rejected: the hedge is far too small for a full SVXY position. Feb 2018 −87/−88 % vs −90 % held, max DD −91/−93 %, return 28-29 %/yr vs 30 % (arithmetic). Calls pay ~9x in Feb 2018, so 1 % a month covers ~10 % of the loss |
| H39 | Volatility traffic light (Pau, video WZ9yQO08ATc; edge board 21-23): per-asset OLS of SVXY/GLD/VIXM returns on ln(VIX3M/VIX), VIX − realised, ln VIX + controls (SPY trend, Δ real yield, release days), NW + block bootstrap, discovery to 2018 / confirmation 2019+; monthly light = argmax predicted return/risk, 3 configs | −0.10 | 0.12 | 0.65 | 0.66 | rejected. 18 signed slopes all Holm p = 1; OOS R² < 0 in all 6 cells; SVXY-on-curve is t 1.9 on the same-day return (16:00 vs 16:15) and t 0.9 one day later. Only release days (a control) were significant to 2018 (SVXY +37 bp/day) and faded after. H33 with the same 1-day skip: 4.0 %/yr, DD −27 % (vs 6.3 %, −18 %) |
| H40 | The video's traffic light as rules (Pau): expanding percentile of VIX or VIX/VIX3M; < 60 % → SVXY, 60-97.35 % → GLD, top 2.65 % → VIXM; executed at the signal close or the next close | 0.55 | 0.71 | 0.18 | 0.08 | rejected, but the closest of the vol family (placebo p 0.060). Full sample ratio at the close 29.6 %/yr, Sharpe 0.73, max DD −55 %, Feb 2018 −8 %, Mar 2020 +164 %; at the next close 26.0 %, DD −62 %, Feb 2018 −42 %. The edge depends on deciding with ~15:55 values: needs intraday VIX/VIX3M to confirm. Re-test with 2027 data |
| F-PM25 | Niche Polymarket stage 1 (edge board 24-25, `polyniche.py`, backfills `pm_universe` 200k closed binaries + `pm_universe_prices` uniform sample): calibration by price bin × horizon × activity known at the time, «action» questions, neg-risk long shots; event-clustered SE, discovery < Jul 2025 / confirmation | — | — | — | — | 0 of 69 cells pass. Consistent pattern: the first outcome priced 0.15-0.70 one day before closing wins 4-10 c less than its price in both halves (best: 0.30-0.50, mid activity, −9.9 c / −9.9 c, p 0.043 / 0.003, BH q 0.002) but discovery has < 100 events per cell. Candidate for a fresh, never-used sample; prices are 12-hour last trades, no books |
| H41 | Fresh-sample confirmation of the F-PM25 lead: first outcome at 0.15-0.70 one day before closing (12,000 new markets) | — | — | — | — | **relationship valid**: gap −4.3 c (p 3e-8), −5.9 c at 0.30-0.50, −5.5 c at 0.50-0.70, −0.2 c at 0.15-0.30; same in both eras; active markets −3.6 c. Not tradable by the registered 8 c round trip; live books show a median 3 c spread (≈1.5 c to enter and hold to resolution), depth ≈ $480 within 2 c: stage 2 needs its own registration and a forward test |
| H42 | Stage 2 of H41: buy the second outcome when the first trades 0.15/0.30-0.70 one day before closing; costs = half-spread 1.5 c + taker fee 0.05 q(1-q) (data-api price checked = book midpoint); third untouched sample, 20,000 markets | 3 | 1.07 | 0.78 | 0.26 | **rejected** (DSR 0.78, boot p 0.070; holdout not opened). Gross gap still ≈ −4 c; net +1.0 / +1.6 / +1.1 c per share (all / Yes questions / sports), at a 3 c half-spread −0.5 / +0.1 / −0.4 c. Taker execution eats it; only a maker (resting bids, no fee) version could keep it, and that needs live books forward |
| H43 | Polymarket BTC/ETH/SOL/XRP strike and range markets vs a zero-drift lognormal on Binance 7/30-day realised vol (price at its own timestamp, spot known then); buy the model's side when the gap is over theta; discovery on 2025 (10,518 markets), test only on 30,293 markets resolving after 10 Dec 2025 | 2 | 9.83 | 1.00 | 0.00 | **passed** (boot p 0.002, holdout Jun-Dec 2026 Sharpe 13.1; Brier model 0.0518 vs market 0.0563; theta 0.08: +19.7 c/share at 1 c half-spread + fee, +18.7 c at 2 c). Comes almost all from new listings (first 12 h +26 c, after 48 h +3.9 c) and SOL/XRP (BTC +1.1 c). **Void after the execution check (25 Dec):** with real trades, only 13 % of bets could fill $10 within 2 h, and those net −0.3 c (maker bids −2.4 c to −0.4 c). The +22 c sits on mids of books nobody traded (SOL/XRP fills 5-6 %, real prices ~20 c worse than mid). Not real |
| H44 | Polymarket NYC daily high temperature buckets vs NOAA NBM (KLGA) more than 24 h ahead; discovery 2025, test only on 3,577 markets of 2026 | 2 | −2.62 | 0.07 | 0.57 | **rejected**: Brier market 0.063 vs model 0.075; θ 0.08 −2.8 c, θ 0.12 −1.8 c a share. The 2025 lead (+10 c early, +3 c late) had decayed |
| H45 | (discovery only, not registered) Polymarket crypto strike markets on the full 2025 trade tape: HAR vol on 1-minute Binance returns, empirical fat tails, logistic blend with the last traded price, boosting with order flow; taker fills at later real asks and maker fills only when a real trade crosses | – | – | – | – | **stopped at discovery**: blend Brier 1.6-1.9 % better than the price in both halves, but taker and maker P&L change sign between Feb-Aug and Aug-Dec 2025 (B is one month, Nov 2025). Follow-up with the Deribit option smile (risk-neutral probability): best Brier in both halves, but Polymarket tracks it (corr 0.99) and taker P&L flips sign again. `findings/H45_discovery_tape.md` |
| H46 | (discovery only, not registered) Polymarket «Up or Down» 5-minute markets (BTC, ETH, SOL, XRP): 404,213 outcomes, Binance 1 s, full tape of 2,200 markets of the 60 s TWAP era (Aug-Nov 2026); fair value from the Binance TWAP vs the price to beat | – | – | – | – | **stopped at discovery**: the market beats the fair value (it sees Chainlink live); taker −1 to −3 c (disc) vs +0.1 to +2.8 c (conf); maker −0.2 to −4.1 c in both. Resolution switched to a 60 s TWAP on 7 Aug 2026 and fees changed three times. `findings/H46_updown5_discovery.md` |
| H47 | Polymarket daily temperature buckets (all cities): passive Yes bids on cheap buckets (last trade 0.03-0.15 or 0.15-0.40, bid 1-3 c below) 12-48 h before the local day ends, filled only when a taker trades through; 2,000 random events (21,893 markets, 3.1 M taker trades, Jan-Dec 2026). From the winning-wallets study (`findings/_wallets_study.md`) | −0.73 | 0.04 | 0.06 | 0.66 | **rejected**: −0.02 to −2.5 c a share; sellers who hit the bids know more. The best weather wallets' edge is their forecast model, not the cheap side. `findings/H47_pm_weather_cheap_maker.md` |
| H48 | (discovery only, not registered) ECMWF IFS HRES open data (650 runs, 53 stations, `backfill.ecmwf_points`) calibrated point in time as the makers' model on the H47 sample | – | – | – | – | **stopped at discovery**: price beats the model (Brier 0.057 vs 0.072); filtering H47 fills by model edge helps, but only 1 of 12 cells is positive (+1.1 c, 559 fills), and there the model is overconfident (28 % vs 8.6 % won). `findings/H48_weather_ecmwf_discovery.md` |

Reading: the textbook premia (trend, carry, momentum, positioning) are weak or gone in liquid ETFs and futures
since 2000 once costs, out-of-sample selection and every trial are counted. H2 and H7 are the only ones near the
line; re-testing them needs data newer than their runs, and every new variant counts as a trial.

Crypto (24 Dec, H18-H21b): nothing passes. Two things worth knowing. (1) Cross-sectional momentum among Hyperliquid
perps (H19) is the only one with a placebo far in the tail; it needs more history, not more variants: re-test it
once 2027 adds a year. (2) The liquidation-magnet idea is wrong in sign: with either map, more estimated short
liquidations above than long ones below predicts a *lower* BTC price over the next 1-24 h (rank IC -0.05 to -0.07
at 1 h, t -12 to -17; beyond a 2x ratio the next 6 h go toward the bigger side only 47 % of the time). The effect is
about 4 bp an hour, below a 14 bp round trip, and was found after looking: a contrarian version would be a new
hypothesis on data newer than this run. Reading the heatmap as «price is pulled to the biggest cluster» is not
supported; it describes where forced orders sit, not where price goes next.
