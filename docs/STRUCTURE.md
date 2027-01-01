# Terminal structure · map, overlaps and plan

Owner: `terminal-organizer`. Written from the code of `index.html` on 23 Dec 2026 (branch `claude/project-thread-g2h4k9`). Charts internals are not covered here: the `charts-specialist` agent handles them.

How navigation works: `route()` shows `[data-view]` from `VIEWS`. Sections are `SECT[view]` + `[data-sec]` via `secShow`. The three nav layers are the F-bar `<nav class="fk">` (F1–F8 = `VIEWS[0..7]`), the side menu `SIDE`/`SIDE_MX`/`GTAG`/`VTAG`, and the command line `CMDS0` → `CMDS`, plus the search index `searchIndex()`.

## (a) Current map

### TODAY (3)
| View · hash | Key | Shows | Data | Render |
|---|---|---|---|---|
| Today `#today` | D | New prints, z-moves, regime changes vs yesterday (`tdRegimes` ← `brainRegime`), divergences (`rulesEval`), next 72 h | `S.macro`, `S.mkt`, `S.gex` | `todayRender` |
| Monitor `#monitor` | F1 | Map, wire, panels: Macro thermometer (`p-mac`), Markets 24/7, Swing scanner (`p-scan`), Alerts | world.json, HL, news | `drawMap` |
| Calendar `#cal` | F5 | Catalyst countdown | `D` calendar, FF | — |

### MACRO (9 — over the 7 limit)
`SCR` eco · infl · labr · grow · hous · fed · liq · fisc · term. Each screen = strip (`STRIPS`) + table + chart + cells `MXSEC(scr)`, plus `mod` (models), `anal`, `lect` on all screens.

| Screen | Extra cells (`MXSEC`) |
|---|---|
| 1 eco Summary | `surp` surprise index |
| 2 infl | `expc`, `contrib`, `mom`, `map` |
| 3 labr | `tfn` real-time payroll taxes |
| 4 grow · 5 hous | — |
| 6 fed | `dots`, `curva` Treasury curve, `taylor`, `subast` auctions |
| 7 liq | `liqx`, `plumb`, `cot` CFTC |
| 8 fisc | `tfn` (again), `subast` (again) |
| 9 term Thermometer | `termPage` (6 areas, 50 indicators) |

### MARKETS (5)
| View | Sections (`SECT`) | Render |
|---|---|---|
| Machines `#flow` (M) | res, lvl, gam, vc, lev, cta, cal | `flowRender` |
| Bonds `#bonds` (T) | res, curve, priced, real, cycle, supply, guide | `bondsRender` → `bd*` |
| FX `#fx` (F7) | res DASHBOARD (9 pairs: spot, 1W/1M/3M, vol, z, trend, CTA, 3M carry, carry/vol; DXY, regime, strongest KPIs), rates RATES & CARRY (OECD 3M/10Y via FRED, €STR/EA 10Y for EZ; 5y regression «fair value» on the 10Y differential), pos POSITIONING (CFTC TFF, `S.treas.cot` FX keys), regime DOLLAR REGIME (`fxSmile`, DXY–SPX 63d), seas SEASONALITY (9 pairs + DXY + gold), corr CORRELATIONS | `fxRender` → `fxRes`/`fxRates`/`fxPos`/`fxRegime`/`fxSeas`; `corr` = `heat()`+`roll()`+`#rp` on **`D.corr` from the 16-Dec seed** (to remove, step 6) |
| Sectors `#sect` (F4) | res, teo, ciclo, rot, val, tip, disp | `sectRender` |
| Commodities `#cmdty` (F6) | curve CURVES & CARRY, inv INVENTORIES, pos POSITIONING (CFTC), oil OIL MODEL · PAPER (v53), supply WHO SUPPLIES | `cmdtyRender` → `cmRender` per section (`S.cmdty` ← `live/cmdty`); oil → `#cm-oil` from `S.oil` ← `{t:'oil'}` / `live/oil`. supply = `mat()` «Who controls what» (`#msel`, 9 `D.cuotas` seed tables, top-3, HHI, bars) + `chokes()` (`D.chokepoints` mb/d, EIA 2023, + `S.ais`); same `D.cuotas` also feeds the Monitor map choropleth (`choro`, map layer: kept) |

### PROBABILITIES (1)
`#prob` (F3): merc, ball (Polymarket whales), anom · `probPage`.

### ANALYSIS (3)
| View | Sections | Notes |
|---|---|---|
| Brain `#brain` (B) | tri TRIANGLE, scan SCANNER (`runScan`: `factorModel`, `backgroundForces`, `anomalies`), moves, mods MODELS (`modsHTML('cerebro')`) | `brainRender` |
| Backtest `#bt` (F8) | — | `evc`, 34 catalysts since 1990 (`D.eventos`) |
| Charts `#studio` (G) | — | Monte Carlo cone (GARCH FHS) per symbol, followed wallets overlay — charts-specialist |

### SETTINGS (2)
`#src` sources + engine form (keys) · colours modal `colorsModal` (THEME button too) · Charts Look › Candles (`COLCFG.candle`). localStorage: 29 keys, three for theme alone (`thm`, `thm2`, `thm3`) plus `uip`.

### Not reachable / dead
| Item | Why |
|---|---|
| F-bar **R LAB** `#lab`, mnemonics LAB/REG/REGRESION/OLS, search entry "LAB REGRESSIONS…" | `lab` not in `VIEWS` → lands on Monitor; `#lab-old` container does not exist, so `regRender`/`labGo` (~30 KB: OLS, HAC, ADF, Engle-Granger) never show |
| Views `v-top`, `v-scan`, `v-empr` | not in `VIEWS`; their mnemonics are filtered out of `CMDS`. Still in the HTML |
| `DISPA:'flow/disp'` | flow has no `disp` section (sect has) |
| `flowRenderOld` / `#flow-body-old`, `if(k==='corr')` SPY–IEF branch | old flow code, no section points to it |
| `if(0)$('#br-priced')…` in `brainRender` | dead block |
| Mnemonic clashes in `CMDS0` | `ECO` twice (macro/eco, then cal wins), `FX` twice, `TOP`/`NEWS` → top then overwritten → monitor |

## (b) Duplicates and overload

| Same thing | Where | One home | Elsewhere |
|---|---|---|---|
| Growth × inflation cycle (rule `phaseAt`: CFNAI 3m Δ × core CPI 6m−12m) | `sect/ciclo`, `bonds/cycle`, `brainRegime` (Today "CYCLE" row), Brain scan synthesis, `regimeStats` | **brain/regime** (new HMM) | all read `macro.regime`; `phaseAt` stays only as fallback |
| Cross-asset correlations | `fx/corr` (stale seed), fx/regime DXY–SPX 63d, `sect/disp` avg corr, macro chart CORRELATION mode, liq rolling corr | **brain/xasset** | remove `fx/corr`; others keep their one contextual line + link |
| Models library | Brain MODELS (`cerebro`) and macro `mod` cell on every screen | macro `mod` cells | drop Brain MODELS; `cerebro` models go to macro/fed `mod` (search already sends them there) |
| "Scanner" ×3 | Monitor `p-scan` (HL swing), `v-scan` (orphan, same `S.scan`), Brain SCANNER (macro factor scan) | Monitor for HL; Brain MOVES for macro | delete `v-scan`; merge Brain SCANNER into MOVES |
| Treasury curve | macro/fed `curva`, bonds/curve | bonds/curve | link in macro/fed |
| Treasury auctions | macro/fed `subast`, macro/fisc `subast`, bonds/supply | bonds/supply | drop both macro cells (fisc keeps a link) |
| Payroll tax receipts `tfn` | macro/labr, macro/fisc | macro/labr | drop from fisc |
| CFTC positioning | macro/liq `cot` and bonds/supply both render `cellCot` over **all 14** TFF keys (equity, UST, FX), fx/pos again for FX | one home per asset: rates → bonds/supply, FX → fx/pos, equity index → flow/cta, commodities → cmdty/pos (new, step 11) | drop macro/liq `cot`; `cellCot(el,keys)` filtered per home; `COT` → bonds/supply |
| News wire | Monitor, `v-top` (orphan) | Monitor | delete `v-top` |
| Theme settings | THEME button, colours modal, `thm/thm2/thm3/uip` | colours modal + `uip` | migrate old keys once |
| Followed wallets (owner asked to remove) | Charts overlay `GC.wal`, `walRender`, engine `wallets`/`wfills`/`wadd`, `wfol` | — remove | charts-specialist + engine (`collector.mjs`, then `tools/stamp.py`) |

Overlap check for the three new features:
| New | Existing nearby | Decision |
|---|---|---|
| Macro regime HMM | `phaseAt` (6 callers), Macro Thermometer, Summary | Absorbs `phaseAt`. Thermometer stays (it answers "how much risk", not "which regime") and links to it |
| Cross-asset PCA | `fx/corr`, Brain `factorModel` (5 factors, 60 s), Lab ADF/Engle-Granger (dead code) | Absorbs `fx/corr`; reuses `aligned`/`lret` and the Lab `adf()` code for pairs; `factorModel` stays in MOVES |
| Scenario risk | Charts Monte Carlo (one symbol, forward cone), Backtest (event study), `regimeStats` | Charts MC stays (different question). Stress replay can reuse `D.eventos` windows; links to Backtest. Regime-conditional stats use the HMM states |

## (c) Plan

Homes for the new features (no new screen: Brain becomes the "models and risk" view, Macro stays the data view):

| Feature | View · section key | Side menu | Mnemonic (`CMDS`) | Computed in |
|---|---|---|---|---|
| Macro regime (4-state HMM, probs, transition matrix, history) | `brain/regime` · REGIME | ANALYSIS › Brain › REGIME | `REGIME`, `RGM` (and `REG` repointed from dead lab) | `collector.mjs` next to `buildForecasts` → `macro.regime` (FRED monthly since 1999); client fallback = `phaseAt` |
| Cross-asset (PCA, absorption ratio, Δ correlations 63d vs 252d, cointegrated pairs + z) | `brain/xasset` · CROSS-ASSET | ANALYSIS › Brain › CROSS-ASSET | `XA`, `PCA`; `CORR` repointed from fx | client, from `S.mkt` (63 series) |
| Scenario risk (portfolio → VaR/ES, max DD, stress 2008 / Covid 2020 / 2022, regime-conditional) | `brain/risk` · RISK | ANALYSIS › Brain › RISK | `RISK`, `VAR`, `STRESS` | client for VaR/ES/DD on `S.mkt`; portfolio in localStorage `risk` |

Data constraint: `mkt` holds 5 y from Yahoo (shared copy ~520 days), so 2008 and 2020 are not in it. Stress replay needs either an engine command (like `yq`) that fetches `range=max` for the portfolio symbols on demand, or FRED daily proxies (VIXCLS, DGS10, BAMLH0A0HYM2, DTWEXBGS, DCOILWTICO) mapped through betas. Without the engine, show "2008/2020 need the desktop engine" and keep 2022. Text: scenarios with levels only, "Not investment advice".

Brain sections after the change (`SECT.brain`): `tri` TRIANGLE · `regime` REGIME · `xasset` CROSS-ASSET · `risk` RISK · `moves` MOVES & CAUSES (old SCANNER merged in). Old hashes: `brain/scan` → `brain/moves`, `brain/mods` → `macro/fed`.

Steps, in order (each with what the user notices):
1. **DONE (council ORG-1, 23 Dec)** **Fix dead navigation** — F-bar: replace `R LAB` with `T BONDS`; drop `lab` from `VTAG` and from the search list; repoint `LAB/REG/OLS` to `brain/xasset` (pairs live there). Fix `CMDS0`: `ECO` → macro/eco only (calendar keeps `CAL`), one `FX`, `DISPA` → `sect/disp`, `TOP/NEWS` → monitor. *User: every key and command lands where it says.*
2. **Delete orphans** — `v-top`, `v-scan`, `v-empr` sections and their `route` map entries; `flowRenderOld`, the flow `corr` branch, `if(0)` block in `brainRender`; Lab UI code (keep `adf()`/Engle-Granger helpers for step 6). *User: nothing visible; smaller page.*
3. **DONE (council ORG-2, 23 Dec)** **Remove repeated macro cells** — `MXSEC`: drop `curva` and `subast` from fed, `tfn` and `subast` from fisc, `cot` from liq; leave a one-line link in each. `COT` → `bonds/supply`, `SUBASTAS/AUC` → `bonds/supply`. *User: each table appears once.*
4. **Brain reshaped** — `SECT.brain` as above; MODELS out (to macro/fed `mod`), SCANNER merged into MOVES; side label "Brain · models & risk". *User: Brain has 5 clear tabs.*
5. **Regime** — engine `buildRegime` (Gaussian HMM, 4 states, growth = CFNAI-MA3 / INDPRO, inflation = core CPI 6m vs 12m; states labelled by mean signs: Goldilocks, Reflation, Stagflation, Slowdown) → `macro.regime`; `brain/regime` renders probabilities, transition matrix, state history; `phaseAt` callers read it. Run `tools/stamp.py`. *User: one regime, the same in Today, Sectors, Bonds and Brain.*
6. **Cross-asset** — `brain/xasset`; remove `fx/corr` (and its F-bar label becomes "FX"); `CORR` → here. *User: live correlations instead of the 16-Dec seed.*
7. **Risk** — `brain/risk` with portfolio editor, VaR/ES 95/99, max DD, stress table, regime-conditional table (uses step 5). *User: one place for "what if".*
8. **Menu within limits** — MACRO 9 → 7: Thermometer becomes a section of Summary (`macro/eco`, cell `term`; `TERM` and `#macro/term` redirect), Housing folds into Growth (`hous` → cell of `grow`; `HOUS` redirects). PROBABILITIES (1 entry) moves into MARKETS (6 entries) → 5 groups. Keep digit keys 1–7 in step with `SCRK`.
9. **Settings** — one colours modal (THEME button opens it), migrate `thm/thm2/thm3` into `uip`; SRC keeps sources and engine only.
10. **Wallets out** (charts-specialist + engine): remove `GC.wal` overlay, `walRender`, `wfol`, engine `wallets/wfills/wadd`. Polymarket whales (`prob/ball`) are not wallets-following; keep unless the owner says otherwise.
11. **Commodities & FX institutional** (detail in section (e)) — `#cmdty` gets `SECT.cmdty` = `curve` CURVES & CARRY · `inv` INVENTORIES · `pos` POSITIONING (CFTC) · `supply` WHO SUPPLIES (today's page, unchanged content); `route` map `cmdty:chokes` → `cmdty:cmdtyRender`; side entry gets `SUBS('cmdty')`. `#fx`: `corr` removed (step 6), `rates` renamed CARRY & VALUE and gains the BIS REER table; 5 tabs. Foreign official custody (WMTSECL1) goes to `bonds/supply`, one linked line in `fx/regime`. `cellCot` split by asset class (no CFTC table shown twice). Engine: `{t:'cmdty'}` → `live/cmdty` + `snapshot.json`; optional `eiaKey` in the Sources form only. *User: F6 becomes a real commodities desk (curves, stocks, positioning, supply); FX answers «cheap or rich» on two horizons; no CFTC table appears twice.*

Council round 2 (23 Dec), applied:
- Steps 1 and 3 done. `CMDS` is now the single `CMDS0` literal (no filtered copy, no `Object.assign`); `CMDFN` holds the commands that run a function (HELP/KEYS/`?` → shortcuts sheet `keysSheet`, BTC/ETH → Charts on that market, EA/EURO/ECB and US/USA → `macro/eco` with the region switched, SOKO → drawer). `route()` redirects `#lab` → brain/xasset, `#top`/`#empr/*`/`#scan/bloq` → monitor, `#scan` → brain/scan (markup of the orphan views stays until step 2).
- New mnemonics: TRI, TRIANGLE, NOWC, NOWCAST, GDPNOW → brain/tri; MOVES → brain/moves; M → flow, T → bonds; YIELD CURVE, 2S10S → bonds/curve; SPX, SPY, S&P → sect/res; DXY → fx/regime; EURUSD → fx/res. `SUBASTAS/AUC` and the search entry «Treasury auctions» → bonds/supply.
- Letter keys D/M/T/B/G open Today, Machines, Bonds, Brain and Charts outside text boxes (not while Charts is open; in Macro, T keeps cycling the transform). `?` opens the shortcuts sheet. Ctrl+K and `/` focus `#cmd`, which now shows live suggestions (`fuzzy`, ↑/↓, Enter, Esc): an exact command wins, a suggestion is taken only if picked or if its score ≥ 60. Search ties are broken by importance (headline before components). `.sectabs` are WAI-ARIA tabs (roving tabindex, ←/→/Home/End).
- Macro: fed drops `curva` and `subast`, fisc drops `tfn` and `subast`; the cell index row links to Bonds › Curve, Bonds › Supply and Jobs. `cellList` prunes keys in `mxlay` that no longer exist.
- `node tools/nav_check.js` (static): no duplicate `CMDS0` keys, every command/F-bar/side/search target is a live or redirected view with an existing section, every F-bar letter bound. Exit 1 on failure; menu limits only warned (MACRO 9 until step 8). Run it with the other checks.

Every step: keep old hashes and mnemonics working (redirect), keep `SIDE`, F-bar and `CMDS0` in step, then the checks in `CLAUDE.md`.

## (d) Official data, nowcasts and on-chain (v43)

No new view, no new side-menu entry, no new F-key. Checked against `index.html` on 23 Dec 2026 (WIP branch: `#mx-rg` US / EURO AREA switch already in the Macro header).

| New | Existing nearby | Decision |
|---|---|---|
| BLS / BEA values for US series (same FRED ids, badge BLS/BEA, "r" when revised) | Every Macro table, strip and chart reads `MS()` | Replace in place: one value per id, FRED only fills older history. Badge + "r" in the table row only (not in strips) |
| Euro area (`rg:'ea'`, 13 series) in eco · infl · labr · grow · fed · liq via `#mx-rg` | FX › RATES & CARRY uses OECD monthly `IR3TIB01EZM156N` / `IRLTLT01DEM156N` (`FXR.EZ`, `fxLast`); FX dashboard EUR/USD; Calendar shows EUR FF releases | Macro EURO AREA is the home of euro-area macro. `FXR.EZ` reads `EA_ESTR` and `EA_10Y` when present (OECD stays as fallback and for the other 8 countries), so one euro rate is on screen. EUR/USD stays in FX, EUR releases stay in Calendar; their surprises go to `macro/eco` `surp` (groups `ea_infl`, `ea_grow`) under the EA switch. Bonds stays US only. hous · fisc · term show "US only" under EA, not empty tables |
| External GDP nowcasts (GDPNow history, NY Fed + 80 % band) vs Sokovia bridge nowcast | FRED `GDPNOW` in `STRIPS.grow`, grow table, recession line (`GDPNow … %` in the rec text); Brain › TRIANGLE Fig. 2 (`triPolicy`: market vs Sokovia view vs anchor vs track record) | **Home: Brain › TRIANGLE**, not REGIME. It is the same question TRIANGLE answers (Sokovia model vs outside views, tested OOS): one row "Real GDP this quarter (% SAAR)" in `triPolicy` (sv = bridge, anchor = GDPNow, ref = NY Fed, rec = DM test) plus Fig. 3 "GDP nowcasts this quarter" (GDPNow update path, NY Fed band, bridge). Dispersion = spread of the three in that row. REGIME shows only one line (dispersion as growth uncertainty) linking to `#brain/tri`. Macro `GDPNOW` stays as data (strip + row), fed by the Atlanta series instead of FRED; its strip cell links to `#brain/tri` |
| On-chain liquidity: (a) stablecoin net issuance 7/30/90d by issuer and chain, (b) BTC/ETH spot ETF flows 5/20d, ETF BTC vs mined, (c) Aave v3 USDC/USDT borrow + utilisation vs SOFR, (d) MVRV, 30d Δ realised cap; composite = (a)+(b) in $ | Monitor `p-mkt` Markets 24/7 (HL price, OI, funding, 1 h flow); Monitor `p-scan`; Charts `S.cf` (order flow, liquidations, walls) and watchlist funding; macro chart template `HL:BTC ; NETLIQ`; Flow `lev` = **equity leveraged ETFs**, not crypto | **Home: Machines `flow/chain` ON-CHAIN LIQUIDITY**, four blocks in the order a–d, the composite on top. Derivatives positioning (funding, OI, liquidations) stays in Monitor and Charts: not repeated in `chain`. No Brain block: add the composite as one input of `xaCalc` so it shows in the existing CROSS-ASSET correlation-shift table, and one line in `chain` "63d corr with Δ NETLIQ and BTC" linking to the `HL:BTC ; NETLIQ` chart. SOFR is only the reference line in (c), its home stays `macro/liq` |

Navigation entries:
| Item | Side menu | F-key | `CMDS0` |
|---|---|---|---|
| Euro area | MACRO screens (switch, no entry); state in `mxlay` or a new `mxrg` key | — | `EA`, `EURO`, `ECB` → `macro/eco` with region `ea` |
| GDP nowcasts | ANALYSIS › Brain › TRIANGLE (existing) | — | `NOWC`, `NOWCAST`, `GDPNOW` → `brain/tri` |
| On-chain | MARKETS › Machines › ON-CHAIN LIQUIDITY (`SUBS('flow')`, automatic) | — | `CHAIN`, `ONCHAIN`, `STABLE`, `ETFFLOW`, `MVRV` → `flow/chain` |

Menu stays at 6 groups, max 5 entries (MACRO 9 until plan step 8). `SECT.flow` goes to 8 tabs: acceptable for tabs; if trimmed, `cal` FLOW CALENDAR is the candidate to fold into Calendar.

## (e) Commodities & FX institutional (plan step 11)

Checked against `index.html` / `collector.mjs` on 23 Dec 2026. Filter: official or exchange primary data only (exchange futures via Yahoo, EIA, CFTC, BIS via FRED, Fed H.4.1 via FRED), each block answers one trader question, no new view, no new F-key. Left out (no quality free source): FX risk reversals / implied vol, cross-currency basis, real-rate differentials (OECD CPI on FRED discontinued), PMIs.

### Decisions per candidate
| Candidate | Form | Home | Why there, and what is not repeated |
|---|---|---|---|
| A. Futures curves (WTI, Brent, Henry Hub, gold, silver, copper, corn, soybeans, wheat) | **section** (the main table of the view) | `cmdty/curve` CURVES & CARRY | Curve shape and roll yield are the commodity equivalent of FX carry: first thing a desk checks. Spot price, 1M % live only here (not in a separate dashboard) |
| D. Gold vs 10Y real yield (DFII10) and DXY | **one block** (KPI line + small residual chart) under the CURVES table | `cmdty/curve` | Gold's curve is just financing, its driver is the real rate: the block replaces gold's carry reading. Charts template «10-year real rate versus gold» and the Brain MOVES rule stay (different form: free chart / event rule); the block links to the template. No new tab |
| B. EIA inventories vs 5-year range (US crude ex-SPR, Cushing, gasoline, distillates, SPR, natgas storage) | **section** | `cmdty/inv` INVENTORIES | Weekly, the most watched fundamental for energy; nowhere else in the terminal. Without `eiaKey`: one line «needs a free EIA key in Sources», no empty chart |
| C. CFTC disaggregated COT (managed money, producer/merchant, swap dealers; % OI, 3Y pctl, Δ wk) | **section** | `cmdty/pos` POSITIONING (CFTC) | Same table format as `fx/pos` and `cellCot` (one reading rule across the terminal). Different dataset (Disaggregated, futures only), so no overlap with TFF rows |
| Seed «Who controls what» (`D.cuotas`) + chokepoints / AIS | **section**, content unchanged | `cmdty/supply` WHO SUPPLIES (last tab) | Structural, annual data: kept but moved from the landing page to the last tab; header shows source and data year. Monitor map choropleth keeps the same seed as a map layer (geographic form, not a repeat of the bars) |
| E. BIS REER (US, EA, JP, GB, AU, CA, CH, NZ, MX, CN; monthly) | **table + one column** | `fx/rates`, renamed CARRY & VALUE | «Is it cheap?» already lives in `fx/rates` (rate-differential fair value, 5y). REER is the same question on the long horizon: second table in the same section (per currency: REER, z vs 10Y mean, 10Y percentile, 1Y Δ, reading cheap/rich/neutral), plus one column «REER z» in the existing fair-value table so both horizons sit on one row. Not added to DASHBOARD |
| F. Foreign official custody holdings WMTSECL1 (weekly) | **one KPI + chart** | `bonds/supply` SUPPLY & POSITIONING, between auctions and COT | It is Treasury demand: `bonds/supply` already shows indirect bidders at auctions (`cellAuc`, `ind`), so «who buys Treasuries» stays in one place (level, 4w and 13w Δ, 3Y chart). `fx/regime` gets one line only (13w Δ + link «→ Bonds › Supply»): sharp falls = central banks selling USTs to defend their currency, a dollar-funding signal |

### Removals and shrinks
- `fx/corr` CORRELATIONS: removed (step 6). `#fx/corr` and `CORR` → `brain/xasset`. Delete `heat`, `roll`, `#fxw`, `#rsel`, `#rp`, the ResizeObserver on `#v-fx` and the `corr` branch of `fxRender`; `D.corr` no longer read. FX lead text drops «and cross-asset correlations»; side label stays "FX" (search label "FX & CORRELATIONS" → "FX").
- `cellCot` (all 14 TFF keys) is shown today in macro/liq and bonds/supply, and its FX rows again in fx/pos. Becomes `cellCot(el,keys)`: bonds/supply = TU, TY, US; flow/cta = ES, NQ (is the trend crowded); FX keys only in `fx/pos`; macro/liq `cot` cell removed (step 3) with a one-line link. `COT` → bonds/supply.
- Commodities landing page: «Who controls what» stops being the first screen (moves to `supply`); nothing else is deleted.
- Gold stays in `fx/seas` (it already sits next to DXY there and has no seasonality home in cmdty); no gold seasonality is added to cmdty.

### Final section lists
**COMMODITIES `#cmdty` (F6)** — `SECT.cmdty`, 5 tabs (4 + `oil` in v53), render `cmdtyRender` → `cmRender` per section:
1. `curve` CURVES & CARRY — table, 9 contracts: front price, 1W/1M %, front−12M spread %, annualised roll yield, state (backwardation / contango), 3Y percentile of the spread; click a row → term-structure chart (today, 1M ago, 1Y ago). Under it: gold block (fair value from DFII10 + DXY, gap, z; link to the Charts template). HOW TO READ.
2. `inv` INVENTORIES — 6 EIA series: level, Δ week, vs 5Y average (%), position in 5Y min–max range; selected series chart with the 5Y seasonal band. Next release time (Wed crude, Thu gas). Needs `eiaKey`.
3. `pos` POSITIONING (CFTC) — managed money net % OI, 3Y pctl, Δ wk; producer/merchant and swap dealer net % OI; reading column (same thresholds as `cellCot`); Friday release.
4. `oil` OIL MODEL · PAPER (v53, owner's request) — container `#cm-oil`, data `S.oil` (`{t:'oil'}` → `live/oil`, pipeline `oil-quant-satellite/` started by `collector.mjs`). Top: badge «Historical test rejected (H41) · forward paper test only» + «Not investment advice». Blocks: today's frozen prediction for WTI `xyz:CL` and Brent `xyz:BRENTOIL` on Hyperliquid (P(green UTC day), paper signal LONG > 0.60 / SHORT < 0.40 / FLAT, frozen time); paper account (200 USDC, open positions with entry / SL / TP, equity curve, trades); forward record (prediction vs outcome, hit rate vs base rate, n); features (value + «collecting, n days» for Sentinel-1 Cushing shadow index, AIS tanker draught Norway/Finland, HL funding, crack spread, DXY: values only, each linked to its home, no second chart); one source-status line per input. No H41 backtest numbers shown.
5. `supply` WHO SUPPLIES — current `mat()` (`#msel`, top-3, HHI, bars) and `chokes()` (chokepoints mb/d + AIS), with source year in the header.
Old hash `#cmdty` → `cmdty/curve` (default first tab).

**FX `#fx` (F7)** — `SECT.fx`, 5 tabs:
1. `res` DASHBOARD — unchanged.
2. `rates` CARRY & VALUE — existing rate-differential fair value table (+ column REER z) and chart; new table «Long-run value (BIS REER, monthly)». Key stays `rates`, so `#fx/rates` and `CARRY` keep working.
3. `pos` POSITIONING (CFTC) — unchanged (sole home of FX futures positioning).
4. `regime` DOLLAR REGIME — unchanged + one line «Foreign official UST custody 13w Δ → Bonds › Supply».
5. `seas` SEASONALITY — unchanged.

**BONDS `bonds/supply`** — auctions · foreign official custody (new KPI + chart) · COT rates only.

### Navigation
| Item | Side menu | F-key | `CMDS0` (new, checked free) |
|---|---|---|---|
| Commodities tabs | MARKETS › Commodities gets `SUBS('cmdty')` (4 sub-entries) | F6 (existing) | `CMDTY`, `MAT` → `cmdty` (kept) |
| Curves & carry | MARKETS › Commodities › CURVES & CARRY | — | `ROLL`, `CTGO`, `CMCURVE` → `cmdty/curve` (`CURVE`/`CURVA` stay bonds) |
| Gold block | (inside curves) | — | `GOLD`, `XAU` → `cmdty/curve` |
| Inventories | … › INVENTORIES | — | `INV`, `EIA`, `CUSHING`, `STOR` → `cmdty/inv` |
| Commodity COT | … › POSITIONING (CFTC) | — | `CCOT`, `MMPOS` → `cmdty/pos` |
| Oil model (v53) | … › OIL MODEL · PAPER (between POSITIONING and WHO SUPPLIES) | — | `OIL`, `OILM`, `PAPER` → `cmdty/oil` (checked free); search entry «Oil model · paper trading» |
| Supply | … › WHO SUPPLIES | — | `CHOKE`, `SUPPLY` → `cmdty/supply` |
| REER | MARKETS › FX › CARRY & VALUE | — | `REER`, `PPP` → `fx/rates` |
| FX COT | MARKETS › FX › POSITIONING | — | `FXCOT` → `fx/pos` |
| Custody | MARKETS › Bonds › SUPPLY & POSITIONING | — | `CUSTODY`, `FOREIGN` → `bonds/supply`; `COT` → `bonds/supply` |
Also fix the duplicate `FX` and `ECO` keys in `CMDS0` (step 1) and the stale `COT:'macro/liq'`, `SUBASTAS/AUC:'macro/fisc'` in `CMDS` (step 3). Search index: add the four cmdty sections and the REER/custody blocks.

Menu stays within limits: 6 groups, MARKETS 5 entries (6 once PROBABILITIES folds in, step 8); `SECT.cmdty` 4, `SECT.fx` 5. v53: `SECT.cmdty` 5 (oil added); no new side entry (`SUBS('cmdty')` follows `SECT`), no new F-key.

### Engine and data (for whoever implements)
- One message `{t:'cmdty'}` → `S.cmdty` = `{curves, inv, cot, ts}`, shared as `live/cmdty` (slim, < 235 KB) and included in `snapshot.json` / `tools/build_snap.py`. REER ids (`RBUSBIS` … `RBCNBIS`) and `WMTSECL1` are plain FRED series → add to the FRED list (`macro.*`), no new message. Run `tools/stamp.py`.
- Curves: Yahoo individual contracts, drop any contract with no trade in 3 sessions or zero volume; roll yield = ln(F1/F2) × 365 / days between expiries; once a day.
- EIA API v2 weekly (petroleum stocks and natural-gas storage routes), 5Y range from the same source; optional `eiaKey` entered only in the Sources form and saved in `config.json` (like `blsKey`), never in code.
- CFTC: Disaggregated futures-only dataset on publicreporting.cftc.gov, same query style as the TFF `cot` job; contract codes verified against the dataset before shipping (WTI, Brent last-day, Henry Hub, gold, silver, copper, corn, soybeans, SRW wheat).
- Texts: scenarios and readings only, «Not investment advice» in every HOW TO READ.

## (f) Brain redesign (v48)

Owner's complaint: Brain does not say what each block answers or how far to trust it ("is my forecast good? what did I forecast for today's print? what history do we have?"). Answer: one map that explains, one scorecard that proves, nothing shown twice. No new view; Brain stays ANALYSIS › Brain (`B`). Plan step 4 (MODELS out, SCANNER into MOVES) is folded in here; it was not yet applied (`SECT.brain` still has `scan` and `mods`).

### Tabs (`SECT.brain`, 7)
`net` NETWORK (default; not «MAP», which is F1 Monitor) · `tri` TRIANGLE · `track` TRACK RECORD · `regime` REGIME · `xasset` CROSS-ASSET · `risk` RISK · `moves` MOVES & CAUSES.

Every tab opens with one line `What this answers` and one `How valid` badge, from a single helper `brQ(sec)`:

| Tab | What this answers | How valid (badge) |
|---|---|---|
| NETWORK | What is happening in each part of the macro machine and how the parts connect | per node: the grade of its model, or «Data only» |
| TRIANGLE | What comes next: upcoming releases, policy and GDP nowcasts vs consensus and market | grade per row (same `fcGrade`) |
| TRACK RECORD | Has the Sokovia view been right, and on which prints | sample size + DM p per model |
| REGIME | Which growth × inflation phase we are in and how likely it is to change | «Fitted in sample, not a forecast test» |
| CROSS-ASSET | What drives markets together and which links have broken | «Descriptive statistics» |
| RISK | What a portfolio would have lost in past stresses and by regime | «Historical replay, not a forecast» |
| MOVES | What moved most and the candidate causes | «Timing only, not causality» |

One grading function `fcGrade(fc)` replaces the ad-hoc mix of `fcSig`/`fcTest` wording everywhere (TRIANGLE, NETWORK, TRACK, Today `tdFcLine`): **A** beats naive, DM p < 0.05 · **B** better than naive, not significant · **C** no better than naive · **–** untested / not enough history. Plain text next to the letter ("beats the naive guess on 140 months, p 0.01"). Limits sentence (revised data, not first-print vintages; vs naive, not consensus) lives once, in TRACK RECORD.

### NETWORK (new section, `brNetHTML`, `brNode(k)`)
- Fixed-layout SVG graph (no force simulation, stable positions), 14 nodes: regime, growth, inflation, labour, Fed/policy, long rates & term premium, credit, liquidity, dollar, equities, commodities, crypto, volatility, recession risk. Nodes are `<button>`-like `role=button` groups, arrow keys walk edges, Enter opens. Edges come from one constant `BRN` (`{from,to,sign,why}`: e.g. inflation→Fed «higher inflation, tighter path», Fed→long rates, long rates→equities, liquidity→crypto, dollar→commodities, credit→recession).
- Node fill = state of its headline series (z vs 10 y, theme colours, no new palette); a ring marks nodes with an active divergence (`rulesEval`) or a model grade A.
- Click → side panel, five fixed rows, all from data already in `S.*`/`macro.*`: (1) **What it is**: 2 plain sentences (reuse `macro-lectura.json` / `SPH_TEO` texts where they exist); (2) **Now**: level, change over the header horizon, and the `rulesEval`/`tenYearSplit` lines that concern this node (this is where the old Conclusions card and TRIANGLE Fig. 4 go); (3) **History**: one 10-year chart of the headline series with recessions shaded (existing SVG line helper, watermark via `wmTag`); (4) **Sokovia forecast**: next value, consensus, gap, grade, link «track record →» `#brain/track` filtered to that model; nodes without a model say «No Sokovia model: data only»; (5) **Drivers**: chips for connected nodes (click walks the graph) + one «Full screen →» link to the home screen (inflation → `#macro/infl`, long rates → `#bonds/curve`, credit → `#macro/cred`, liquidity → `#flow/chain` / Macro liq, dollar → `#fx/regime`, commodities → `#cmdty/curve`, crypto → `#flow/chain`, vol → `#flow/vc`, recession → `#macro/rec`, regime → `#brain/regime`, growth → `#brain/tri`).
- A «Now» strip above the graph: the 3 highest-severity lines (what the Conclusions card used to show), each clickable to its node.
- Selected node is memory only (`BR.node`), no new localStorage key and no third hash segment.

### TRACK RECORD (new section, `trackHTML`)
1. Scorecard: one row per Sokovia model (cpi, core, pce bridge, payrolls, unemployment, claims, retail, gdp bridge, fed path, infl5, recession): grade, n, since, RMSE vs naive, skill, DM p, hit rate.
2. Chart for the selected model: OOS forecast vs actual vs naive (last 10 y) + rolling 24-month RMSE ratio below.
3. «Latest prints»: Sokovia (frozen before release) · consensus · actual · who was closer, today's print first. Summary line: «closer than consensus on w of n» (replaces the live-record sentence in TRIANGLE's footnote and `fcRecord` there).
4. The limits paragraph (moved from TRIANGLE Fig. 1 source note, which keeps only the method names).

### Removals and moves
- `#br-concl-w` Conclusions card: removed (its lines → NETWORK «Now» strip and nodes).
- TRIANGLE Fig. 4 divergences: removed (→ NETWORK nodes). Today's alert links (`todayRender`, «active divergences → Brain · Triangle», KPI link) → `#brain/net`. `tdFcLine` stays → `#brain/tri`.
- TRIANGLE footnote live-record sentence and `rk=fcRecord()` use → TRACK.
- `scan` SCANNER: `runScan` output (factor model, background forces, anomalies) becomes the top of MOVES; header `⟳ SCAN` button removed (MOVES runs it on open, a small ⟳ inside MOVES reruns). Header chips 1W/1M/… shown only on NETWORK and MOVES.
- `mods` MODELS: `modsHTML('cerebro')` → Macro › Fed cell `mod` (plan step 4). Dead `if(0)` blocks in `brainRender` deleted.
- Header: h2 «BRAIN · Models, track record and risk», lead = one sentence; side label «Brain · models & risk».
- `localStorage.trifc`: kept only as fallback when `fchist` is missing (engine off and no public copy); not shown separately.

### Navigation literals to change (nav_check must pass)
- `SECT.brain` literal (line ~694) as above.
- `route()` redirect map: `scan` → `brain/moves` (was `brain/scan`); inside brain: `#brain/scan` → `#brain/moves`, `#brain/mods` → `#macro/fed`; `#brain` with no section → `#brain/net`.
- `CMDS0`: `MAP` stays `monitor` (F1 MAP & NEWS owns the word, so the tab is called NETWORK, not MAP); add `NET`, `NETWORK`, `BRAIN`, `BMAP` → `brain/net`; `TRACK`, `RECORD`, `VALID`, `SCORE` → `brain/track`; `SCAN`, `ESC` → `brain/moves`. Keep `TRI/NOWC/GDPNOW`, `REGIME`, `XA`, `RISK`, `MOVES`.
- `CMDFN` none. Search index (line ~1533 list): add «Brain map», «Track record / forecast accuracy», drop «Scanner» and «Models (brain)» entries or repoint them.
- `SIDE` ANALYSIS › Brain uses `SUBS('brain')`, so it follows `SECT` automatically. F-bar unchanged (`B`). `keysSheet` text: no change. `$('#br-go')` handler removed with the button.
- Menu limits unchanged (ANALYSIS 3 entries).

### Engine and data (for whoever implements; run `tools/stamp.py`)
- `buildForecasts` already computes every OOS error but sends only aggregates. Add per model the OOS path `[ref, forecast, actual, naive]`, last 120 months (quarterly for gdp, overlapping windows flagged for infl5).
- Persistent log `fclog.json` in `~/.terminal-geomacro`: on each macro run, for every calendar release in the next 48 h freeze `{key, ref, t, sv, rmse, cons}`; when the print lands add `act`. Append only, never rewritten (same rule as `official.json`).
- One message `{t:'fchist'}` = `{oos:{model:[…]}, log:[…last 200]}` → `S.fchist`, `live/fchist` (< 120 KB, own doc: `macro` is near 256 KiB) and `snapshot.json` via `build_snap.py`. Also a `rec` event type so the research DB keeps it.
- `tools/brain_smoke.js`: add a synthetic `fchist` and assert NETWORK renders 14 nodes, each panel has the five rows, TRACK scorecard non-empty.

What the user notices: Brain opens on a clickable network that says, node by node, what is going on, how it connects and whether to trust the Sokovia number; TRACK RECORD answers «was my forecast good, what did it say for today, since when»; the Conclusions card, Fig. 4, SCANNER and MODELS tabs disappear; nothing new outside Brain. Not investment advice.

## (g) Edge research in the terminal, 24 Dec 2026

Input: `docs/RESEARCH.md` §7 (H1-H24, all rejected), `docs/edge-board/14`, `15`, `16`. Nothing passed the gate, so Brain gets nothing and no screen, side entry, F-key or mnemonic is added. What the research does change is how far to trust panels that already exist. Each tested panel gets one validity line, and sentences our own tests contradict are removed.

| # | Candidate | Decision |
|---|---|---|
| 1 | CTA validity | **Yes.** Machines › TREND CTA (`flowCta`): `brQ('flow/cta')` at the top (new `BRQ` key; the `flow/` prefix avoids clashes with Brain keys). *Answers:* «Where a trend-following model would be long or short, and the prices that flip it tomorrow.» *How valid:* «Daily returns track the DBMF managed-futures replicator (corr 0.54, 2019-26). Not validated as a measure of real CTA positions (0.08 against CFTC leveraged-fund S&P net). Re-checked on 2027 data.» In its HOW TO READ, «which is where real CTAs start selling or buying in size» → «where the model changes sign». The `mechSummary` row, FX CTA column and Today KPI are unchanged: the line has one home |
| 2 | Research ledger | **No.** It is not a signal and changes no decision. Showing it would break «rejected findings are never shown». It lives in `docs/RESEARCH.md` §7 (stop 30 Jun 2027) |
| 3a | Dealer gamma (H4, H22, H23) | **Yes.** Machines › DEALER GAMMA (`flowGam`): `brQ('flow/gam')`, *How valid:* «Tested 2011-26: gamma tracks the size of the day's range (rank corr −0.52), but adds nothing to the VIX for the next 5 days and does not tell whether a move continues or reverses.» |
| 3b | HOW TO READ claims our tests refuted | **Remove, add nothing.** `fxRates` (~l.2273): drop «carry/vol above ~0.3 has historically made carry trades attractive» (H9). FX › POSITIONING (~l.2308) and Commodities › POSITIONING (~l.2383): «crowded trades whose unwind accelerates / unwind violently» → «crowded positioning» (H6). Commodities › CURVES (~l.2351): keep the roll description, drop wording that the roll can be harvested (H5) |
| 3c | Liquidation map (H21, H21b) | **Yes, via `charts-specialist`.** Tooltip on the liquidation-map toggle: «Where forced orders sit, not where price goes next (tested on BTC 2020-26).» Same words in SOKO's `get_chart` description (~l.3918) |
| 3d | Stale cash-index open | **No.** No screen uses the ^GSPC open. It is a data rule and stays in RESEARCH.md |
| 3e | Term-premium share of 10y moves (H24) | **No.** Bonds › REAL (`bdReal`) already splits the 10y move into real, breakeven and Kim-Wright term premium. The stock rule was rejected |
| 3f | H18, H19, H10/H14 readings | **No.** These were rejected or need more history: re-test them in 2027 |

Plan (navigation unchanged):
1. **Add** `BRQ['flow/cta']` and `BRQ['flow/gam']`, prepended in `flowCta` and `flowGam`. *User: one «How valid» line on two Machines tabs.*
2. **Edit** the four sentences in 3b and the CTA one. *User: no promises our tests refuted.*
3. **Hand off** 3c to `charts-specialist`.
4. **Checks:** `node --check`, `nav_check.js`, and `qa_sweep.js` on flow/cta, flow/gam, fx/rates, fx/pos, cmdty/pos and cmdty/curve.
5. **Future promoted finding:** a row in Brain › TRIANGLE or a badge in its Machines tab, with its frozen `signals` record, through this agent.
## (h) Oil model · paper (v53, owner's request)

Checked against `docs/STRUCTURE.md` and `index.html` on 24 Dec 2026. Section of an existing view (`cmdty/oil`), not a new view; no F-key; side entry via `SUBS('cmdty')`.

| Overlap | Home stays | Decision in `cmdty/oil` |
|---|---|---|
| HL funding | Monitor `p-mkt`, Charts watchlist (section (d): derivatives positioning not repeated) | value + collecting status in the features table only, link → Charts |
| DXY | `fx/regime` | value only, link |
| Cushing (EIA stocks) | `cmdty/inv` | the Sentinel-1 shadow index is a different series; link «EIA Cushing → Inventories» |
| AIS ships | `cmdty/supply` `chokes()` (ships last hour) | tanker draught Norway/Finland is a different measure; value only |
| WTI/Brent price and curve | `cmdty/curve` | no price chart in `oil`; equity curve of the paper account only |
| Source status | header `#mode`, Today `.tdbar`, SRC | one line per oil input inside the tab only; not added to SRC or Today |
| Forward record | `brain/track` is for macro release models; research `signals.ndjson` holds only promoted/candidate hypotheses | own record in the tab; not shown in Brain, Today or TRACK (H41 rejected: only validated signals go into Brain) |

What the user notices: one new tab in Commodities between POSITIONING and WHO SUPPLIES; `OIL`/`OILM`/`PAPER` jump there. Nothing else moves. Labels say paper signal, scenarios only, «Not investment advice».

## (i) Oil model · see everything (owner's request, 24 Dec 2026)

Pau: see the traded Hyperliquid asset in a double chart with the dollar and Brent, the brain, the satellite pictures, the history of all stored data and of every trade, and connect the Hyperliquid testnet. Replaces the (h) rule «no price chart in `oil`»: this chart is not a market screen, it is the trade record drawn on prices (markers, stops, gaps); the curve, carry and price context stay in `cmdty/curve`. Everything stays inside `cmdty/oil`: no new view, no F-key, no side-menu entry (still `SUBS('cmdty')`), nothing in Brain, Today or TRACK (H41 rejected; only validated signals go to Brain).

### Layout (`cmOil` split into four sub-tabs)
Sub-tab strip `#ol-tabs` (`.sectabs` style, arrow keys like other tabs), state `OLT.tab`, localStorage `oltab`, hash third segment like `mxRoute`: `#cmdty/oil` = LIVE, `#cmdty/oil/brain`, `#cmdty/oil/sat`, `#cmdty/oil/hist`. `route()` passes the third segment to `oilTab(k)`; `cmOil(el)` renders the header + `OILR[tab](el)`.

Header on every sub-tab (one place, never repeated below):
- `.oilb` badge (unchanged text: H41 rejected · forward paper only · Not investment advice).
- Status line `#ol-mode` (`oilModeLine(O)`): `PAPER` or `TESTNET` chip · account value (paper equity, or testnet account value) · heartbeat age · «Runs only while this PC is on and the terminal is connected. Grey bands = PC off; a missed 00:03 UTC freeze is not back-filled.» · «Change mode in Sources ›».
- `.oltd` TO DO box, only when not empty (unchanged).

| Sub-tab | Content (render function) | From where today |
|---|---|---|
| LIVE (`oilLive`) | double chart `#ol-ch` (`oilChart`), then tiles `.kp` (WTI, Brent, account), open positions table, 6-step flow `.ofw` + validation bar `.ofv` | tiles, positions, flow: same tab |
| BRAIN (`oilBrain`) | `oilWhy` bars + diary `.obj` (full 150), model inputs table (`OILF`), HOW IT WORKS | same tab |
| SATELLITE (`oilSatTab`) | quicklook `#ol-img` + chips, archive: every scene grouped by month, shadow-index line `#ol-sarch` (`oilSarChart`) with EIA Cushing weekly as a thin second line (link «EIA Cushing → Inventories ›», no table repeated) | chips: same tab (was last 12) |
| HISTORY (`oilHist`) | trade log `#ol-trades`, frozen predictions (moved here), equity chart `#cm-oileq` (moved here), data store `#ol-store`, hash-chain line | partly new |

Removed: the «Data sources» list (its lines become `#ol-store` rows; step 1 of the flow keeps the one-line summary). The forward-record `<p>` under the tiles stays only in step 6 (it said the same thing twice).

### Double chart (`#ol-ch`, `oilChart(svg, O.chart)`) — light SVG in the tab, not the Charts canvas
Reason: Charts is Hyperliquid-only, cannot draw paper trades or frozen signals without touching `gcDraw` internals (charts-specialist territory), and the owner wants the record and prices on one picture. A link «Open xyz:CL in Charts ›» calls `gcSet('xyz:CL')` and goes to `#studio` for real chart work.
- Coin switch `WTI · xyz:CL` / `Brent · xyz:BRENTOIL` (`OLT.coin`), range `30D · 1h` / `180D · 1d` (`OLT.tf`).
- Pane 1 (70 %): candles of the selected coin; the other oil as a line on the same $/bbl axis (Brent `BZ=F` daily, or `xyz:BRENTOIL` hourly), so the spread is visible. Markers from `paper_trades`: ▲/▼ entry at `entry_t`, ✕ exit at `exit_t` (colour by net P&L), dashed SL/TP segments from entry to exit, tooltip with size, reason, net USDC, mode. Frozen 00:03 UTC signals as small dots on the pane floor (LONG green, SHORT red, flat grey). Grey bands for `O.gaps`.
- Pane 2 (30 %): DXY (`DX-Y.NYB` daily) line, own axis, same x.
- Uses `tickFmt`/`axEdge`, tagged `wm` (watermark); no new colours (candles from `COLCFG.candle`).

Data, keeping `live/oil` under 235 KB (target ≤ 120 KB):
- In the state (pipeline writes, also in `live/oil` and `snapshot.json`, so the public copy shows the daily chart): `chart.d = {t0, cl:[[o,h,l,c]…], bz:[…], br:[c…], dxy:[c…]}` 180 daily bars, prices in cents as ints (≈ 12 KB); `trades` last 60 closed + open, compact arrays (≈ 9 KB); `gaps` ≤ 50 `[t0,t1]` intervals > 15 min without an `hl_live` row, last 90 d (≈ 2 KB); `sar.scenes` all `[day, index]` (≈ 2 KB/yr); journal stays at 150.
- On demand (engine on only, like `oilImg`): `{cmd:'oilSer', coin, tf:'1h'}` → `{t:'oilser'}` (`oilSerSet`), engine reads `data/processed/export/chart_1h.json` (30 d × 2 coins, written hourly by `run_paper.py`). Never in `live/*`.
- Engine `slimOil(st)` before `dbPut('oil')`: if JSON > 230 KB, cut journal to 50, then trades to 20, then drop `chart`.

### History (`oilHist`)
- Trade log `#ol-trades`: every row of `paper_trades` (id, mode, model, coin, day, side, size, entry time/price, SL, TP, exit time/price, reason, fees, funding, net). Filters: mode (paper / testnet), coin, month, won/lost. Footer: n, hit %, net USDC. CSV button → `saveFile('oil-trades.csv', …)` (downloads capability, already declared).
- Frozen predictions table (moved from the main page) with the same CSV button (`oil-predictions.csv`), and the hash-chain line: «paper_log.ndjson · N lines · chain verified ✓ / broken at line k · last hash abcd…» (`record.chain`, verified by `run_paper.py` daily).
- Data store `#ol-store`: one row per DuckDB table (`yf_daily`, `eia_cushing`, `hl_candles` 1d/1h, `hl_funding`, `hl_live`, `ais_tanker`, `sar_cushing`, `predictions`, `paper_trades`): rows, first, last, source status (the old sources list). CSV only for small tables (`yf_daily`, `sar_cushing`, `eia_cushing`); large ones show the file path (`data/processed/oil_quant.duckdb`) to query with DuckDB.
- Full data on demand: `{cmd:'oilHist'}` → `{t:'oilhist'}` (`oilHistSet`): engine relays `data/processed/export/{trades.csv, predictions.csv, store.json, small tables}` written by `run_paper.py` at 00:05 UTC and after each exit. Without the engine, HISTORY shows the 60 trades in the state and says so (`emptyState`).
- Satellite archive lives in SATELLITE (not repeated here).

### Testnet connection (one home: Sources)
- Sources form (`#cfg`, `loadCfg`/save): select `oilBotMode` (paper | testnet), `hlTestAddr` (public testnet account address), `hlTestSecret` (password field: «Hyperliquid TESTNET API wallet private key. Create it yourself at app.hyperliquid-testnet.xyz › API. Testnet only, never a mainnet key.»). The owner types it; saved only in config.json on his PC; never in code, chat or `live/*`.
- Engine passes `OIL_BOT_MODE`, `HL_TESTNET_ADDR`, `HL_TESTNET_SECRET` as env to `run_paper.py` on restart. Bot keeps the hard guard: base URL must be `TESTNET_API_URL`, otherwise stay paper.
- Bot writes `bot.testnet = {addr: 0x12…ab, value, margin, at, error}` (account value from `clearinghouseState` incl. the `xyz` dex). `#ol-mode` shows TESTNET · value · last error (e.g. «xyz:CL not listed on testnet: staying paper»). Paper and testnet trades stay separate by `mode`; account tile follows the active mode.

### Navigation (nav_check must pass)
- `OIL`, `OILM`, `PAPER` → `#cmdty/oil` (LIVE, unchanged). New in `CMDS0`: `OILH` → `#cmdty/oil/hist`, `OILSAT` → `#cmdty/oil/sat`. Old `#cmdty/oil` keeps working.
- Search hashes added for the three sub-tabs; no F-key, no `SIDE` change.

What the user notices: OIL MODEL · PAPER opens on LIVE with the oil chart, trades and signals drawn on it and the dollar underneath; BRAIN, SATELLITE and HISTORY tabs; a status line saying PAPER or TESTNET and that it runs only while the PC is on; CSV downloads of trades and predictions. Nothing outside the tab moves.

### (i') Owner override, same day: one screen, no sub-tabs
Pau found four sub-tabs too many clicks. `cmOil` is now one dense screen: status bar (mode chip, H41, heartbeat, PC-on note, data-health dots, Sources link) · grid with the live chart (1H · 3W default from `st.chart1h`, live last candle and price tag from `st.live`; 1D · 6M from `st.chart`) on the left and WTI / Brent cards (probability on the 40/60 gauge + top 3 LightGBM pushes) and the account card (open positions, validation bar, 6 step chips) on the right · row of three boxes: diary, Cushing quicklook + shadow sparkline, last 12 trades + CSV · one `<details>` «History, stored data and method» with the full trade log and filters, equity, frozen predictions, hash chain, model inputs, data store and HOW IT WORKS. The dollar pane is built from Hyperliquid's xyz:EUR, xyz:JPY, xyz:GBP perps with DXY weights, scaled to Yahoo's DXY (xyz:DXY is delisted). `OILH`/`OILSAT` now land on `#cmdty/oil`.

## (j) v57 plan · evidence layer, RECORD, relations, polish (coordinator's «plan h», 25 Dec 2026)

Owner approved (25 Dec): the safe polish from `docs/council/v57/05_synthesis.md`, big idea 1 (evidence layer + one record) and «relationships from the data we already have». Letters (h) and (i) were taken by the oil model, so this is (j). Checked against `index.html` on 25 Dec. **No new view, no new tab, no F-key.** Menu after: 6 groups, MACRO 7.

### Overlaps found (from the code)
| What | Where today | Home | Elsewhere |
|---|---|---|---|
| Regression / correlation of two series | (1) chart modal `vizDraw` modes `corr` (rolling 63d/12m) and `scat` (plain β, R², no HAC, no lag, no split); (2) orphan Lab `labRun` (OLS HAC, VIF, ADF, Engle-Granger, Granger, 70/30 OOS, rolling β, Oster) whose UI `regRender` mounts on `#lab-old`, which no longer exists, so `LAB`/`REG`/`REGRESION`/`OLS` → `brain/xasset` land on PCA with no regression; (3) Macro › liq `liqx` (own HAC + lead-lag for net liquidity → S&P) | Brain › CROSS-ASSET block RELATIONS (`relHTML`) | modal `scat` keeps the quick look + «Open in Relations ›»; Lab UI deleted, its maths kept; `liqx` stays (it is a fixed, explained test) and links to Relations |
| «How valid» statements | `BRQ` (9 keys), toggle tooltips (liq map, (g) 3c), oil «in-sample» text, `fcGrade` chips | one registry `EVID` + one badge helper `evB` | free-text validity lines removed where `EVID` covers them |
| Forward records | Brain › TRACK RECORD (`trackHTML`, fclog/fchist), `trifc` (TRIANGLE «yours»), oil Books table in `cmOil` | Brain › RECORD (tab key `track`) | `cmOil` keeps the trade detail; RECORD shows one row per book + link |

### 1 · Evidence layer
Registry, one literal next to `BRQ` (maintained by this agent from `docs/RESEARCH.md` §7; nothing computed):
```js
const EVID={ 'studio/lm':{s:'refuted',h:'H21,H21b',src:'Binance BTC 1h 2020-26',note:'Where forced orders sit, not where price goes: price moved away from the bigger side.'}, … };
// s: 'tested' ● | 'descriptive' ◐ | 'insample' ◌ | 'untested' ○ | 'refuted' ×
```
- Helper `evB(key)` → `<span class="evb ev-{s}" title="{note} · {src} · {h}">{glyph} {word}</span>`; `brQ(k)` prepends `evB(k)` to its «How valid» span when `EVID[k]` exists (one component, not a second band). Models: `evG(G)` maps `fcGrade` A → tested, B → descriptive («better, could be luck»), C → refuted («no better than naive, DM»).
- Colours: tested `--up`, refuted `--dn`, the rest `--mu` outline (amber stays for active items). Canvas/SVG layers show the glyph in their chip/legend (Charts via `charts-specialist`).
- Rule: a refuted block may stay only as data (levels, sizes) and its wording must not make the refuted claim; the × badge says why. The badge shows the H-id and one line, never the strategy or its numbers (owner's exception to «rejected findings are never shown», 25 Dec).
- `tools/nav_check.js`: every `EVID` key is a real `view/section` (or `studio/*`, `cmdty/oil/*` sub-key) and every `h` has a file in `research/findings/`.

First batch (key → s · where it renders):
| Key | s | Renders in | Change |
|---|---|---|---|
| `studio/lm` LIQ HEATMAP | refuted H21/H21b | Layers toggle, `lmFuelHtml` header, `gcLegend` chip | pools labelled «forced-order levels», never «target/magnet» (`gcLiqRead`, `lmClusters` tags) — charts-specialist |
| `studio/ofp` `gcOF` patterns | insample | legend chip when `GC.ofp` on | «in-sample · untested» next to each stat |
| `cmdty/oil/pb` `oilPlay` | untested | `oilPbH` card title | **remove liquidation pools from `oilPlay` targets** (targets = session/PDH-PDL/opposite zone only); pools stay as axis tags with × |
| `cmdty/oil/lq` oil liq map | untested (note: H21 sign reversed on BTC) | Layers ▾ item | — |
| `cmdty/oil/zn` `oilZones` | insample | held-rate text «held x % · in-sample» | — |
| `cmdty/oil/xr` `oilXR` | tested while its 68 % band hits 62-74 %, else untested (cone already hidden) | DAY ±xσ chip | — |
| `cmdty/oil/es` `oilES` | descriptive | I-beam tooltip | — |
| `brain/tri` rows (`triCard`, `triPolicy`) | from `fcGrade` | grade chip becomes `evG` | `BRQ.tri` How valid adds «markets were better calibrated on CPI (Brier 0.093 vs 0.110)» |
| `brain/net` links (`netHTML`, `brCorr`) | descriptive | panel «connections» rows; nodes use `evG` | — |
| `flow/cta` `flowCta` | descriptive (tracks DBMF 0.54, not a flow measure: CFTC 0.08) | existing `brQ` | — |
| `flow/gam` `flowGam` | tested for range size (rank corr −0.52), not direction | existing `brQ` | — |
| `cmdty/curve` roll yield (`cmCurve`), `cmdty/pos` (`cmPos`) | descriptive (H5, H6) | section header | — |
| `fx/rates` carry (`fxRates`), `fx/pos` (`fxPos`) | descriptive (H9, H6) | section header | — |
| `brain/moves`, `brain/xasset`, `brain/risk`, `brain/rel` | descriptive | `brQ` | `brain/xasset` corr(SPY, IEF) row: tested (F2) |
| `brain/regime` | insample | `brQ` | — |
| `today/surp` Today card 1 «vs trend σ», card 5 vs consensus | descriptive (H3) | card headers | — |
| `cal/f3` CPI / payroll rows | tested (F3) | `cal()` chip «2y moves ≈ 2-3× normal» | the validated F3 finally has a home (a chip, not a screen) |

### 2 · RECORD (inside the existing tab)
- `SECT.brain` label TRACK RECORD → RECORD; key `track`, hash `#brain/track` unchanged; `CMDS0` adds `RECORD`, `TRACK` stays. `trackHTML` gains chips: SOKOVIA MODELS (today's content) · OIL PAPER · MY SCENARIOS.
- OIL PAPER: one row per book from `S.oil.st.bot` / `bot_v2` (equity, trades, win, avg R, PF, chain ✓ from `st.chain`) + «Open in Oil ›»; the Books table in `cmOil` stays the detail home.
- MY SCENARIOS: localStorage `scn` = append-only list `{id,t,sid,op:'>'|'<'|'in',lv,lv2,by,p,note,h}` with `h = SHA-256(prev.h + canonical JSON)` (`crypto.subtle`), scored when `by` passes against `mser`/`MS()`; hit rate, Brier by stated probability bucket. TRIANGLE «yours» (`trifc`) rows are scored in the same table (read, not moved). Export/import JSON via `saveFile` (per-browser storage). Kill: < 10 scenarios in 90 days → hide the chip.
- Signal register: not shown until a hypothesis is promoted (would need an engine relay of `db/signals.ndjson`; deferred). RISK RADAR bands: not approved, out.

### 3 · Relations (Brain › CROSS-ASSET, block `#xa-rel`)
- Not a new tab (Brain stays 7). `xaHTML` appends `relHTML()`; `relRun(spec)` built on the kept Lab maths: `labRaw`/`labTr`/`labFill`/`labShift`/`labData`, `ols(y,X,hacAuto(n))`, `adf`, `adfNoC`, `pearson`, `tP`. State in localStorage `rel` (replaces `lab`; migrate once, then remove `lab`).
- Series in the page (one picker, `srcName`): `MS()` FRED + official (~181, D/W/M; in the public copy) · `S.mkt.d` 63 Yahoo daily (`MKT_SYMS`, ~520 days shared) · new `XH:<sym>` monthly since 1999 from `S.xh.mr` (cumulated to an index) · `NL:` net liquidity `trNetLiq()` and `tser('tga'|'rrp'|'walcl')` · `CH:` stablecoins / ETF flows / MVRV from `S.chain` · `HL:<coin>` daily via `srcPts` (engine). Missing sources greyed with `emptyState` wording. Not offered: `gex` (Cboe 403), cmdty curves (short history), oil state.
- What it computes, honestly: frequency = coarsest of the pair (D/W/M), monthly macro X lagged 1 by default (look-ahead guard as in `labRun.lookahead`); default transform = changes (log returns for prices, Δ for yields/spreads/rates/macro); levels allowed only with ADF on both + Engle-Granger residual — if «trend together, residual not stationary» the level fit is hidden and a red line says «spurious». Output: β, HAC t (Newey-West, `hacAuto`), R², n, period; rolling 1y corr (252 D / 52 W / 12 M) with `tchart`; lead-lag corr(X₍t−k₎, Yₜ) for k = −K…K (10 D / 8 W / 6 M) with ±2/√n band; discovery 60 % / confirmation 40 % (chronological) with verdict «holds in both halves» (same sign, |t| > 2 in both) / «discovery only» / «sign flips»; session counter «N pairs tried: about N×5 % pass by chance». Badge ◐ «Descriptive · not a tested edge», footer «Not investment advice». One button «⧉ Copy as hypothesis» (TOML stub for `research/hypotheses/`, clipboard only).
- Starter chips (`REL_PRE` replaces `LAB_PRE`), from F1-F3 and `_attribution.md`: SPY ~ IEF daily, rolling corr (F2) · ^VIX ~ SPY |return| weekly, lead-lag (F1) · GLD ~ UUP weekly (dollar ≈ ¼ of gold) · SI=F ~ GLD weekly (≈ 70 %) · TLT ~ ^TNX Δ weekly (≈ 85 %) · CL=F ~ HYG weekly (oil mostly unexplained). F3 stays in Calendar (event days, not a pair).
- Entry points: `CMDS0` REL, RELATIONS, BETA → `brain/xasset` (+ scroll `#xa-rel`; LAB/REG/REGRESION/OLS already there, now they land on it); search entry «Relations: regress any two series»; modal `vizDraw` `scat` line «Open in Relations ›» passing the pair; Charts right-click Compare already opens the modal (no canvas change). Macro `liqx` gets a link.

### 4 · Polish (exact places; R = risky)
1. **24 h + one formatter**: `hm`, `hms`, `dt`, `fdate` (l.693-696, `en-US` 12 h) → `en-GB`, `hour12:false`, Europe/Madrid via `madT`; `cal()` drops «UTC» for `madT` + `tmZ`; whale times (`probPage`); `fromShared` `en-US` label (l.3794). City clocks keep their zones.
2. **H21 note**: done by `EVID['studio/lm']` + `oilPlay` targets change above (canvas wording: charts-specialist).
3. **MACRO 9 → 7 (R)**: `term` → cell `term` of `eco` and `hous` → cell `hous` of `grow` through `MXSEC`; drop both from `SCR` (so `SCRK`, digit keys 1-7, `SIDE_MX`, `STRIPS` follow). Risk: `SCR.hous` ids feed `ecTable`, `MLX.pantallas`, `MLX2.modulos[].pantalla` and `mxlay`; remap pantalla `hous`→`grow`, `term`→`eco`. Redirect `#macro/term`, `#macro/hous` in `route()`; `CMDS0` TERM → macro/eco, HOUS → macro/grow; nav_check menu warning becomes a failure.
4. **Delete orphans (R)**: sections `v-top` (l.365), `v-scan` (l.369), `v-empr` (l.606), `SECT.scan/empr`, `empr:emprPage`/`top:` in the route map, `emprPage` + `$('#v-empr')` lines (l.3754, 3785), `flowRenderOld`, Lab UI (`labForm`, `labPickHTML`, `regRender`, `labGo`, `labOut`, `labSub`, `labScatter`, `labScan`, `LABV`, `LAB_PRE`, `.lab*` CSS). Keep the maths (shared by `liqx` l.2129, FX fair value l.2289, `cmGoldFit` l.2933, Relations). Redirects in `route()` stay. Risk: a leftover `$('#v-…').hidden` throws; run the console check.
5. **Companies dead click**: l.3784 `#empmini` click → `#empr` loops to Monitor; row click → Charts on that ticker when Hyperliquid lists it, else no handler.
6. **CMDS0 synonyms**: FOMC, FEDMEETING → macro/fed; CREDIT, SPREADS → macro/liq; COPPER, CU → cmdty/curve; POLY, POLYMARKET → prob/merc; WTI, BRENT → cmdty/oil; plus REL/RELATIONS/BETA, RECORD. Unknown command: `toast()` 3 s, neutral (`--mu`), «No screen called «X» · search results below».
7. **«Surpr.»**: Today card 1 header (`todayRender`, `tdPrints`) → «vs trend σ»; Macro `EC_HEAD` → «Surprise» with C / T per cell.
8. **Δ colour**: one rule = colour by direction (up `--up`, down `--dn`) everywhere, incl. Today card 1; economic meaning stays in words; legend «colour = direction» in the card headers.
9. **GO button**: `.cmd span` (l.194, nomura l.40) → `--bg2` / `--mu`; amber only when `#cmd` is focused.
10. **Fonts (R, low)**: drop the all-families Google Fonts `<link>` (l.11); `applyUI` injects one `<link id="fontcss">` for `FONTS[UIP.font]` only (`sys` = none); redraw Charts on `document.fonts.ready` (canvas measures text).
11. **Brain opening node**: l.5031 `BR.node||'regime'` → first `BRN_N` node with data (`regime` only when `macro.regime` exists).
12. **Calendar ↔ TRIANGLE**: `cal()` rows with `fcFor(title)` get «Sokovia x · A» → `#brain/tri` + `triGo('r:'+key)`; `triCard` gets «Calendar ›»; F3 chip (above); FOMC/minutes rows in curated `D.calendario` (dates from federalreserve.gov, verified, not from memory).

Order: 1, 5-9, 11, 12 → evidence layer (page part; charts part to `charts-specialist`) → Relations together with the Lab UI deletion (same code) → RECORD → 3 and 4 last. Checks per `CLAUDE.md`: `node --check` on the main script, `node tools/nav_check.js`, `node tools/brain_smoke.js`, `node tools/charts_smoke.js`, `qa_sweep.js` on today, macro/eco, macro/grow, brain/xasset, brain/track, cmdty/oil, studio, cal; console clean on Today, Macro, Brain · Triangle, Charts.

What the user notices: every reading carries one badge (●◐◌○×); the oil playbook no longer aims at liquidation pools; Brain › RECORD holds models, oil books and his own scored scenarios; Brain › CROSS-ASSET lets him regress any two series with an honest split; times are 24 h Madrid; MACRO has 7 entries; FOMC/WTI/copper/Polymarket commands work.

### Applied (25 Dec, v57 page part)
Polish 1, 5-9, 11, 12 (FOMC rows skipped: federalreserve.gov not reachable to verify dates; fonts item 10 not in the approved order) · evidence layer (`EVID`, `evB`, `evG` = `gBadge`, `brQ` badge, oil playbook without liquidation-pool targets, `calFc` F3 chip; nav_check §6 checks `EVID`) · Relations `#xa-rel` (`relRun`, `relHTML`, `REL_PRE`, localStorage `rel` replaces `lab`; Lab UI deleted, maths kept) · RECORD (`trackHTML` → chips, `trackModels`, `recOil`/`oilBk`, `recScn` with localStorage `scn`) · MACRO 7 (`hous` → Growth table blocks «Housing · …», `term` → cell `term` of Summary, `#macro/hous|term` redirect; nav_check menu limits are failures) · orphans `v-top`, `v-scan`, `v-empr`, `emprPage`, `news`, `scanPage`, `blocksTable`, `flowRenderOld`, `expCurveOld` removed. Pending for `charts-specialist`: Charts canvas wording and glyphs for `studio/lm`, `studio/ofp`.

## (k) v58 · Systematic positioning replaces Relations (25 Dec 2026, Pau)
Pau: «lo de la regression no le veo el sentido; mira cómo analiza Nomura y haz lo mismo». Relations (`#xa-rel`) is removed; its place in Brain › CROSS-ASSET (still the last block, Brain stays 7 tabs) is `#xa-sys` **SYSTEMATIC POSITIONING**, the cross-asset read of a Nomura (McElligott) note: who is forced to buy or sell across markets on the next move.
- Not a duplicate of Machines: Machines stays the S&P swing desk (flow grid, levels, gamma, vol control, leveraged ETFs, per-market CTA trigger levels, flow calendar). `#xa-sys` adds what Machines lacks: CTA in **$ per market and per asset class** with flat / ±1σ session / ±2σ week scenarios, **risk parity** (BofA's disclosed rule, new), the **sum of systematic equity length** (CTA + vol control + risk parity) with its percentile, the 1-week **asymmetry**, and a plain-English **THE READ** paragraph. It links to Machines › TREND CTA for trigger levels instead of repeating them.
- Code: `SYS_X`, `sysCta`, `sysRp`, `sysCalc` (cache in `XA.c`), `sysRead`, `sysHTML`, `sysCharts`, `sysOpen`; inputs shared with Machines (`CTAP.spx`, `VCP.aum`) plus `SYSP.rp` (localStorage `sysp`). Evidence key `brain/xasset/sys` (descriptive).
- Entry points: commands NOMURA, SYS, SYSTEMATIC, RP, RISKPARITY, POSITIONING, MCE (`CMDFN` → `sysOpen`); search entry «Systematic positioning (Nomura-style)». REL, RELATIONS, BETA, LAB, REG, REGRESION, OLS removed (old `#lab` hash still redirects to CROSS-ASSET).
- Kept from Relations: the series catalogue (`relList`, `relRaw`, `relHas`, `relName`, `relFq`) that RECORD › MY SCENARIOS uses. Deleted: the Relations UI and its maths (`relRun`, `labTr`/`labShift`/`labFill`, `adf`, `adfNoC`, `hacAuto`), the «Try other pairs in Relations» link under net liquidity and «Open in Relations» in the chart modal.

## (l) v60 · EDGE in ANALYSIS, RECORD removed from Brain (25 Dec 2026, Pau + council `docs/council/v60/`)
- New view `v-edge` (`#edge`, ANALYSIS 4 of 7 entries): GATE (tiles, quarantine list, how the gate judges, red flags) · LEDGER (every H and E hypothesis with verdict, OOS Sharpe, DSR, PBO, trials and main reason; filter by family) · MODEL HONESTY (honest first-print test, every model's grade with its basis, latest prints when there are any) · MY FORECASTS (the old MY SCENARIOS, unchanged, same localStorage `scn`).
- Brain loses RECORD (7 → 6 tabs). Removed with it: OIL PAPER copy (lives in Commodities › Oil model), the per-model chart and rolling miss ratio (TRIANGLE's panel already draws the history; its «last 12 tests» line moved there as `trackLast`).
- Redirect `#brain/track` → `#edge/honesty`; TRACK/RECORD/VALID/SCORE/ACCURACY → honesty; new EDGE, GATE, LEDGER, HYP, HYPOTHESES, PMEDGE, HONEST, PIT, MINE, SCN, SCENARIOS.
- Data: static `edge.json` from `python -m src.pipeline report` (research/edgelab), merging the EdgeLab ledger and `research/findings/H*.json`.
- Rule change: (g)#2 said rejected findings are never shown. Pau asked for an EDGE section «to add this», so rejected ideas are shown **only here**, as an audit trail, never as signals elsewhere. Only PASS may feed other screens.


## (m) Stock scanner in ANALYSIS (26 Dec 2026, Pau)
Pau: «el terminal debe quedar intacto, solo que en ANALYSIS vamos a tener scanner de acciones y que recomiende el Brain según lo que haya más patrón o setup». Nothing is removed, renamed or moved: the cleanup in `docs/council/swing/04_organizer.md` change 1 and the Sectors › SCAN idea (change 4) are cancelled.
- **New view `scan`** (one screen, no tabs), ANALYSIS 4 → 5 (brain, scan, edge, bt, studio); 6 groups. Reason for a view: no screen answers «which US stocks are in a setup today»; Brain's tabs are macro, Sectors is MARKETS. Top block «BRAIN · SETUP OF THE DAY» (regime, counts vs 1-year norm, dominant setup, candidates with scenario levels, in-sample stats), then the table. Wording: «candidates», «scenario», never «recommend / buy / sell»; footer «Not investment advice».
- **Navigation.** `VIEWS`: append `'scan'` at the end (F1-F8 = `VIEWS[0..7]`). `SIDE` ANALYSIS `['scan','S','Stock scanner']` after Brain; `VTAG.scan='ANALYSIS'`; F-bar `<a href="#scan"><b>S</b>SCANNER</a>` after BRAIN with `LK.s='scan'` (S is free: Macro uses c h n p r t x, Charts disables letter keys). `route()`: `scan:anc==='bloq'?'monitor':''` (only `#scan/bloq` still redirects), render map `scan:swRender`. `CMDS0`: SCAN and ESC → `scan` (were MOVES); new SCANNER, SCREEN, SCREENER, STOCKS, SETUPS; MOVES and `#brain/scan` stay on MOVES. Monitor's Markets 24/7 row click (`mktRow`, `location.hash='#scan'`) → `#brain/moves`. `searchIndex` screens: `['scan','STOCK SCANNER SETUPS BREAKOUT GAP BASE PULLBACK EARNINGS BREADTH']`.
- **Names.** Prefix `sw` (`S.swu`, `swRender`, `#sw-*`). Taken: `S.scan`/`onScan`/`#scn` (Monitor scanner), `SCN`/`runScan` (Brain MOVES), `SCNL`/`SCNV`/`scn-*` (MY FORECASTS).
- **Brain** gets one line in MOVES & CAUSES (`#br-mvq`, after `brQ('moves')`): dominant setup, its count vs norm, breadth → Stock scanner; nothing without `S.swu`. NETWORK and REGIME are macro and monthly.
- **Evidence.** `EVID.scan` insample (past year, today's survivors); `scan/rsi2` refuted, h HB11 (ETFs), never eligible as setup of the day; others untested with T1/T2 in the note only (no findings file yet, nav_check §6). `BRQ.scan`.
- **Link, don't repeat.** Sector column → `#sect/rot`; S&P levels → `#flow/lvl`; ticker → Charts only when `HLU.list` has it (as `empMini`). Monitor «Swing scanner» (Hyperliquid z-moves) and Companies unchanged.
- **Engine.** `{t:'swu'}` → `live/swu` < 235 KB (`slimSwu`, columns packed); `swu` in `DOCX` and `build_snap.py` `EXPECT`/`keep`, 84 h (Friday close → Monday). Earnings: `startEarnings` drops caps < $20 bn before `{t:'earn'}`; keep its unfiltered rows in the engine for `swu` (no second Nasdaq poll, `earn` unchanged). Run `tools/stamp.py`, `nav_check`, the QA sweep on `#scan`.

- 26 Dec (Pau: «solo candidatos aptos según el régimen»): one opt-in chip «Fits the regime» in the scanner's filter row (`SWV.fit`, localStorage `swfit`, off by default), a line under Brain's read and one in the panel. No new screen. Evidence `scan/fit` = refuted (SW1). XGBoost ranking (SW2) rejected, so nothing else is added.

## (n) 30 Dec · Brain › HEDGE TEAM (v66, Pau)
- Placement by the owner: a Brain tab right after NETWORK (`hedge`), because the desk reads NETWORK. No new view, no new menu group; mnemonics HEDGE, DESK, AGENTS, TEAM.
- Link, don't repeat: the desk reuses NETWORK (`BRN_E`, `brCorr`, `brRules`), REGIME (`S.xh` by `rgAt`), Machines' CTA signal (`ctaSig`), Moves & causes (`causes`) and the options scanner (`S.opt`, watch only, links to `#scan`). It shows only its own output: views, the paper book, the scoreboard and the record.
- Evidence: `EVID['brain/hedge']` untested. Promotion of any agent's rule into another screen goes through the gate first.


## (n) v67 · Sectors › BANKS (30 Dec 2026)
Home: `sect/banks`, a tab of Sectors (banks are a sector; the index is the sector's stress read). No new view. Nothing duplicated: Macro › liq keeps plumbing (repo, TGA, net liquidity) and the BANKS funding table only repeats the few lines the index uses. Commands BANKS, BANK, BANCOS, KRE, FDIC, BSTRESS, SVB; search entry «Bank stress index and map of listed banks».

(o) v68 · Sectors › BANKS deeper: no new screen. CRE × 10-year is a third mode of the existing map/matrix; presets and columns live in the same toolbar and table; H.8 deposits and bank options are one two-column row between the index and the map, inside BANKS. Options stay owned by ANALYSIS › Options; BANKS only reads `S.opt` and links there.
## (n) v69 · FX Repricing Engine, tool 1 (31 Dec 2026, Pau)

| Block | Home | Why there |
|---|---|---|
| Central bank expectations monitor (10 G10 banks: policy, in 3M/6M/12M, priced in 6M, repricing 5D/20D, 2Y, next meeting) | **`fx/cb` CENTRAL BANKS**, new tab after DASHBOARD | It is the FX desk's first question («who is the market repricing?»). Bonds › WHAT IS PRICED stays US-only (fed funds futures, dots); the USD row here shows the same futures path in one line, so nothing is repeated in full |
| Cross vs rate differentials (price, 2Y/3M/6M/12M spreads, policy changes, Δ 5/10/20/60, beta and repricing gap) | same tab, below the monitor | One screen for «rates moved, has the currency?». `fx/rates` CARRY & VALUE keeps the monthly OECD 10Y «fair value» and REER (long horizon); the new block is daily and short horizon |
| FX1 result (Pau's bucket table) | `<details>` in the same tab, EVID `fx/cb` descriptive | Only promoted findings reach Brain; a rejected study is shown where its idea lives, as evidence |

Later tools from Pau's plan, proposed homes (not built): macro surprise by country → `macro/eco` `surp` with a country switch (already US / EA), not a new screen; fair value per cross and time-varying sensitivities → `fx/rates`; CFTC by currency with publication dates → `fx/pos`; catalyst scenarios → Calendar rows; the 45-cross radar and the trade ticket → `fx/cb` once at least one component passes the gate.

## (p) v70 · OPTIONS › STRUCTURAL (1 Jan 2027, Pau)
No new view: the options screen (`scan`) gets two tabs of the same chains, STRUCTURAL (default, long-dated positioning ranked most to least bullish) and TODAY'S FLOW (the v65 flags). Evidence `scan/lt` untested. BANKS keeps reading the flow part (`bkOpt`).
