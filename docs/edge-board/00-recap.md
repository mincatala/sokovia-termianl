# Edge board · 0 · Recap (24 Dec 2026)

Everything the Sokovia research has tried so far, organised. Source of truth: `docs/RESEARCH.md` §7 and
`research/findings/<id>.md`. 23 hypotheses, **221 trials** in `research/registry/trials.ndjson`, **nothing passed the gate**.
Not investment advice.

## 1. The machine we built

* **Recorder** (`collector.mjs`, v45): every useful live event point-in-time to `~/.terminal-geomacro/db/raw` (started 23 Dec, so it holds days, not months).
* **Backfills** (free history, `research-hist/` in the project and `hist/` on the PC): see §4.
* **Gate** (`docs/RESEARCH.md` §4): walk-forward OOS net of costs, DSR over every trial ever run, PBO ≤ 0.30, 2 of 3 subperiods > 0,
  bootstrap p ≤ 0.05, placebo p ≤ 0.05, one-shot holdout, BH-FDR q 0.10 over the family. Timing signals are scored against
  exposure-matched buy and hold (no credit for market drift).
* **Signal register** (`sokoresearch signals`): hash-chained paper trading for promoted/candidate ideas. Empty.
* **Terminal forecasts** (not trades): Brain › TRIANGLE release models (CPI, core CPI, PCE bridge, payrolls, claims, retail), recession model graded **A**
  (NY Fed probit + CFNAI logit, Brier 0.127 vs 0.165), 5y inflation **C**, HMM regime, GDP nowcast bridge.

## 2. Hypotheses by family (OOS net Sharpe · DSR · PBO · bootstrap p)

### A. Classic risk premia / anomalies in liquid ETFs and futures (2000+)
| Id | Idea | OOS | DSR | PBO | Boot p | Note |
|---|---|---|---|---|---|---|
| H5 | Energy roll yield (carry) | 0.23 | 0.00 | 0.41 | 0.14 | first run void (bug booked curve spread as profit) |
| H6 | CFTC speculators extreme, contrarian | 0.18 | 0.29 | 0.09 | 0.14 | |
| H7 | Time-series trend, 20 ETFs vs same-risk long | 0.37 | 0.47 | 0.52 | 0.065 | **closest overall**; raw Sharpe 0.68 vs long-only 0.95 |
| H8 | X-sectional momentum / low vol, 26 country+sector ETFs | -0.23 | 0.00 | 0.45 | 0.87 | |
| H9 | FX carry, OECD 3m rates | 0.00 | 0.15 | 0.65 | 0.49 | |

### B. Macro information (does our macro edge move prices after the fact?)
| H3 | Drift after US macro surprises (2y, 10y, USD) | -0.20 | 0.00 | 0.09 | 0.81 | surprise proxy is right (release-day 2y corr 0.21) but **no drift after the close** |
| H4 | GEX regime: momentum short gamma / reversal long gamma (S&P) | -0.63 | 0.00 | 0.48 | 0.96 | **vol claim holds**: GEX z vs same-day range rank corr -0.52 (-0.26 net of yesterday's range) |

### C. Polymarket (prediction markets, macro buckets, 1,726 markets)
| H10 | Sokovia release forecasts vs PM buckets, ¼ Kelly | -0.51 | 0.04 | 0.49 | 0.81 | market better calibrated (Brier 0.093 vs 0.110); payrolls/unemployment made money, CPI lost |
| H11 | H10 recalibrated + pooled with price | -0.25 | 0.09 | 0.26 | 0.68 | optimal pool puts 10-15 % on Sokovia |
| H12 | CPI m/m vs y/y priced off each other | -2.14 | 0.00 | 0.53 | 1.00 | |
| H13 | Buckets not summing to 100 % | 1.85 | 1.00 | 0.00 | 0.004 | **artefact**: bid-ask in last-trade prices; live books not executable |
| H14 | Long-shots overpriced, buy No | -1.30 | 0.00 | 0.97 | 0.98 | prices < 15 % are calibrated |
| H15 | Fed funds futures vs PM FOMC buckets | 0.86 | 0.76 | — | 1.00 | 14 meetings, 3 bets; futures slightly better calibrated |
| H16 | Favourite underpriced day before (821 non-US buckets) | -0.16 | 0.25 | 0.03 | 0.63 | H10 hint did not replicate |
| H17 | Trade 12 h price moves, never hold the release | -2.00 | 0.00 | 0.00 | 0.98 | reversal = bid-ask bounce (1.2-1.9 c gross < 2 c cost): **the market maker earns it** |

### D. Crypto
| H1 | Funding crowding contrarian (BTC/ETH/SOL) | -0.45 | 0.01 | 0.63 | 0.74 | |
| H2 | Stablecoin issuance → BTC | 0.55 | 0.36 | 0.53 | 0.056 | **closest crypto timing**; subperiods 0.20/0.55/1.22 |
| H2b | Spot ETF flows → BTC | — | — | — | — | waits: chain.json holds one month |
| H18 | BTC/ETH above 20-200d MA else flat | 0.24 | 0.20 | 0.64 | 0.26 | cuts risk (raw 1.1-1.4 vs 0.95), not timing skill; placebo p 0.003 |
| H19 | X-sectional momentum, top-30 Hyperliquid perps, L6/S6 | 0.45 | 0.23 | 0.35 | 0.28 | **placebo p 0.007**; subperiods -1.3/1.3/1.4; 3.5 y too short |
| H20 | Funding carry across perps | -0.13 | 0.07 | 0.56 | 0.53 | funding pays 30-40 %/y, crowded coins keep rising |
| H21 | BTC to liquidation magnets (volume map) | -0.29 | 0.01 | 0.11 | 0.71 | **sign reversed**: more short-liqs above → BTC lower; IC -0.05..-0.07 at 1 h, t -12..-17, ~4 bp/h < 14 bp round trip |
| H21b | Same, OI map | 0.13 | 0.02 | 0.11 | 0.40 | same sign as H21 |

## 3. What the failures teach (facts, not opinions)
1. **Public, slow, well-known signals are priced.** Every textbook premium (trend, carry, momentum, positioning) is weak net of costs and selection.
2. **Several things we measure are *true* but not *tradable* at our cost/speed:** surprise proxy moves the 2y on release day (H3), GEX predicts range (H4),
   liquidation-map imbalance predicts 1 h direction with huge t-stats (H21, wrong sign, 4 bp vs 14 bp cost), PM reversal (H17) = spread.
   The information exists; it is captured *inside the day* or *by the liquidity provider*.
3. **Our forecasts are good forecasts but not better than the market's** (H10/H11: PM more calibrated; TRIANGLE models beat naive, not consensus).
4. **Near misses share short histories** (H19 3.5 y, H2 2017+) or are risk reducers rather than return sources (H7, H18).
5. **The DSR budget is being spent**: 221 trials. Each new variant makes every future pass harder. Breadth of trying is now a cost.

## 4. Data we hold (research-hist/, plus the live recorder on the PC)
| Dataset | Span | Notes |
|---|---|---|
| fred_daily / fred_weekly | 1954/1962 → now | rates, FX, spreads, liquidity series |
| alfred_releases / alfred_more | 1999 → now | first-print vintages (payrolls, core CPI, unemployment, more) |
| yahoo_daily | 47 symbols, 1970 → now | ETFs, ^GSPC, GC=F; open time known |
| squeeze_gex | 2011 → now | GEX **and DIX (dark-pool index, never tested)** |
| cftc_legacy | 10 markets, 1986 → now | |
| eia_futures | 4 energy contracts 1-4, 1983 → Apr 2024 | |
| rates_3m | OECD 3m, 1956 → now | |
| coinmetrics | BTC/ETH price, mcap, MVRV, 2010 → now | MVRV never tested as signal |
| stablecoins | total supply 2017 → now | |
| binance_btc_1h / _oi | 2020 → now, 1 h; OI from Sep 2020 | taker buy volume (`tbqv`) never tested |
| hl_daily / hl_funding_all | 235 perps daily 2020+; 133 perps hourly funding + premium 2023+ | |
| pm_* | 1,726 PM markets, 12 h prices; Fed, macro, other | |
| zq_daily | fed funds front 2023 → now | |
| etf_flows | 1 month | |
| Live recorder (PC) | from 23 Dec 2026 | HL context 5 min, liquidations, GEX, PM, rates 15 min… **the only intraday/microstructure data we will own going forward** |

Engine live sources not yet backfilled: Cboe (403), ForexFactory consensus (current week only), Treasury auctions, NY Fed, Deribit-style options (none), order books (none).
