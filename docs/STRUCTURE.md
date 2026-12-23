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
| FX `#fx` (F7, labelled "FX CORR" in F-bar) | res, rates, pos, regime, seas, corr | `fxRender`; `corr` = `heat()`+`roll()` on **`D.corr` from the 16-Dec seed** |
| Sectors `#sect` (F4) | res, teo, ciclo, rot, val, tip, disp | `sectRender` |
| Commodities `#cmdty` (F6) | — | `chokes` |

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
| CFTC positioning | macro/liq `cot`, fx/pos, bonds/supply | fx/pos (FX), bonds/supply (rates) | drop macro/liq `cot`; `COT` → bonds/supply |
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
1. **Fix dead navigation** — F-bar: replace `R LAB` with `T BONDS`; drop `lab` from `VTAG` and from the search list; repoint `LAB/REG/OLS` to `brain/xasset` (pairs live there). Fix `CMDS0`: `ECO` → macro/eco only (calendar keeps `CAL`), one `FX`, `DISPA` → `sect/disp`, `TOP/NEWS` → monitor. *User: every key and command lands where it says.*
2. **Delete orphans** — `v-top`, `v-scan`, `v-empr` sections and their `route` map entries; `flowRenderOld`, the flow `corr` branch, `if(0)` block in `brainRender`; Lab UI code (keep `adf()`/Engle-Granger helpers for step 6). *User: nothing visible; smaller page.*
3. **Remove repeated macro cells** — `MXSEC`: drop `curva` and `subast` from fed, `tfn` and `subast` from fisc, `cot` from liq; leave a one-line link in each. `COT` → `bonds/supply`, `SUBASTAS/AUC` → `bonds/supply`. *User: each table appears once.*
4. **Brain reshaped** — `SECT.brain` as above; MODELS out (to macro/fed `mod`), SCANNER merged into MOVES; side label "Brain · models & risk". *User: Brain has 5 clear tabs.*
5. **Regime** — engine `buildRegime` (Gaussian HMM, 4 states, growth = CFNAI-MA3 / INDPRO, inflation = core CPI 6m vs 12m; states labelled by mean signs: Goldilocks, Reflation, Stagflation, Slowdown) → `macro.regime`; `brain/regime` renders probabilities, transition matrix, state history; `phaseAt` callers read it. Run `tools/stamp.py`. *User: one regime, the same in Today, Sectors, Bonds and Brain.*
6. **Cross-asset** — `brain/xasset`; remove `fx/corr` (and its F-bar label becomes "FX"); `CORR` → here. *User: live correlations instead of the 16-Dec seed.*
7. **Risk** — `brain/risk` with portfolio editor, VaR/ES 95/99, max DD, stress table, regime-conditional table (uses step 5). *User: one place for "what if".*
8. **Menu within limits** — MACRO 9 → 7: Thermometer becomes a section of Summary (`macro/eco`, cell `term`; `TERM` and `#macro/term` redirect), Housing folds into Growth (`hous` → cell of `grow`; `HOUS` redirects). PROBABILITIES (1 entry) moves into MARKETS (6 entries) → 5 groups. Keep digit keys 1–7 in step with `SCRK`.
9. **Settings** — one colours modal (THEME button opens it), migrate `thm/thm2/thm3` into `uip`; SRC keeps sources and engine only.
10. **Wallets out** (charts-specialist + engine): remove `GC.wal` overlay, `walRender`, `wfol`, engine `wallets/wfills/wadd`. Polymarket whales (`prob/ball`) are not wallets-following; keep unless the owner says otherwise.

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
