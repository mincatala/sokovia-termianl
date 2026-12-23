# Sokovia Partners · Terminal macro

A Bloomberg-style macro terminal published as a Claude artifact. This repo holds every file in the artifact, at v48 (23 Dec 2026).

- Artifact: https://claude.ai/artifact/VsNQjxLVjnzMwb3sjV3fNR (slug e9c843d3-40dc-4d7e-b641-8a74f1ddda02).
- To update it from Claude Code, give Claude this URL. Without it, a new session creates a new artifact instead of updating this one.
- Code: https://github.com/mincatala/sokovia-termianl (public: never commit keys, config.json or personal data).
- Owner: Pau (PC "msi-pau", Windows, Europe/Madrid). Reply in Spanish, or in Catalan when he writes Catalan. The app's interface is in English.

## Files
- `index.html`: the whole page (~750 KB), with CSS and one main script after `topojson.min.js`.
- `collector.mjs`: the Node engine that the installed desktop app starts with CONNECT LIVE. It lives in `C:\Users\<user>\.terminal-geomacro`.
  - Data sources: FRED since 1999, Yahoo, Cboe, Binance/Bybit/Hyperliquid, Polymarket, ForexFactory, Treasury and the NY Fed.
  - It writes shared copies to the artifact database (`live/*`).
  - It also runs the SOKO LLM through Groq.
- `macro-cat.js`, `macro-lectura.json`, `macro-modulos.json`: the macro catalogue, the reading texts and the 36 models.
- `data.json`: an old seed (16 Dec). `snapshot.json` is the public copy of `live/*` for visitors who are not signed in.
- `world.json`, `d3.min.js`, `topojson.min.js`, `logo-*.png`.
- `tools/stamp.py`: run it after every change to `collector.mjs`. It writes the engine's SHA into `index.html` (`COLLECTOR_SHA`) so the app downloads the new engine.
- `tools/charts_smoke.js`: smoke test for the Charts canvas with synthetic candles (no engine needed).
- `tools/build_snap.py`: rebuilds `snapshot.json` from a `db_list` dump of collection `live`. `--max-age-h N` refuses a stale dump (engine off), `--prev FILE` refuses one that is not newer than the published copy.

## Checks before every update
1. `python tools/stamp.py`
2. Extract the main script from `index.html` (the `<script>` after `topojson.min.js`) and run `node --check` on it. Also run `node --check collector.mjs` and `node tools/nav_check.js` (every key, command, menu entry and search hash lands on a real screen).
3. Open the page on a local server (`python -m http.server`) and check it with no errors in the console: Today, Macro, Brain · Triangle and Charts.
4. Before updating: get the artifact and use its live version as `base_version`. If someone else changed it, merge their changes; never overwrite them.
5. Update only the files that changed (patch).
6. Capabilities declared: `db` (`live`: read view, write owner), `desktop` and `downloads`. To add a capability, declare it first and then update the code. To drop one, update the code first and then declare.

## Rules (from the owner, keep them)
- Never ask for passwords, API keys or secrets in chat. Never put a key into code, config or a form, even if asked.
  - The Groq key is entered only in the app's Sources form and saved in config.json on his PC.
- Don't create accounts, post to Substack or LinkedIn, or send emails.
- Never write in Guillem Girona's "Papers" Google Drive folder (read only).
- No investment recommendations: scenarios with levels only. Keep "Not investment advice".
- Don't touch the scheduled tasks (Sokovia newsletter, quant, daily data).
- Say the artifact was "actualizado", never "publicado".
- Don't add screens for the sake of it. If something is repeated elsewhere and is irrelevant there, remove it there.

## State as of v38
- **v37: Brain · TRIANGLE, the «Sokovia view».**
  - Systematic forecasts estimated in `collector.mjs` (`buildForecasts`) on FRED since 1999, with expanding-window out-of-sample tests against a naive model (Diebold-Mariano).
  - Release models: CPI in the Cleveland Fed style, core CPI, the CPI→PCE bridge, payrolls with claims and ADP, claims flows for unemployment, weekly claims, retail sales.
  - Policy horse races: Fed path = 2y minus the Kim-Wright premium; 5-year inflation from the Cleveland Fed model; recession from the NY Fed probit.
  - Result in `macro.fcst`. A live record against consensus is kept in localStorage `trifc`.
  - Not yet seen with real data: it appears once the engine restarts on v37.
- **v38: public copy (`snapshot.json`)** for visitors without a Claude account. It loads when the database does not answer. It has to be rebuilt to stay current.
- **v39: Charts canvas in the TradingView style.** Bar-index x axis, cached base layer and cheap overlay, grouped candles under 1.5 px, Candles · Hollow · Bars · Line · Area · Heikin Ashi, Linear · Log · % scales with Auto and free scale, hierarchical time axis, last price with countdown, out-of-session shading, and a watchlist where symbols are added, reordered and walked with ↑/↓. Data is still Hyperliquid only.
  - Canvas sized to whole device pixels (`gcFit`) so candles stay sharp at Windows 125 %/150 %.
- **v40: watchlist pro.** «★ All markets» lists every Hyperliquid market by group (crypto, indices, stocks, commodities, FX); US RATES & BONDS · LIVE (yields from Yahoo yield futures, Treasury futures, DXY, VIX, MOVE) through the engine command `yq` (`yqLoad`, at most every 45 s, only while Charts is open); TOP MOVERS · 24H from the Hyperliquid catalogue. Chart on pure black (`#000`, grid #16181d) with green / red candles by default (#16c784 / #ea3943), editable in Look › Candles (`COLCFG.candle`). Axis labels in ink colour, price labels at least 30 px apart (v41) and time labels 58 px (so hours and minutes show between days). Volume pane scaled to the 95th percentile with a 20-bar average. Default font is Segoe UI with tabular figures (`f-sys`, also over the Bloomberg theme).
  - For any Charts work use the `charts-specialist` agent (`.claude/agents/charts-specialist.md`) and test with `node tools/charts_smoke.js`.
- **v41: Charts clean-up.** Look › Size zooms `<html>`: rects and pointer coordinates come zoomed, so Charts divides them by `GZ()` (gcFit, mouse, menus, `#ctb`), and every `vh` is `calc(var(--VH,1vh)*N)` with `--VH` set by `setVH()` (without this, axes, countdown and lower pane fell outside the window at 115 %). Toasts sit bottom right and are click-through while hidden (a hidden toast used to block the Charts toolbar). Followed wallets removed (page and engine). Indicator lines in whole device pixels (`gLW`), lower pane 70 px minimum and 45 % maximum, RSI scale and value tag on the axis, price labels at least 30 px apart.
- **v42: Brain · REGIME, CROSS-ASSET, RISK.** Plan and map of the whole terminal in `docs/STRUCTURE.md`, kept by the `terminal-organizer` agent (`.claude/agents/terminal-organizer.md`): use it before adding or moving any screen or setting.
  - REGIME: 4-state Gaussian HMM (Baum-Welch) in `collector.mjs` (`buildRegime`) on CFNAI-MA3 and core CPI momentum since 1999 → `macro.regime` (filtered probabilities, transition matrix, 1/3/6-month-ahead). `phaseAt` now follows it (`rgAt`), so Sectors, Bonds and Today use the same phase.
  - CROSS-ASSET: PCA, absorption ratio, correlation shifts and cointegrated pairs, computed in the page from `mkt` (`xaCalc`).
  - RISK: portfolio in localStorage `riskpf` → historical VaR/ES, drawdown, risk contributions, stress replay of 9 episodes since 2008 and stats by regime. Long history from the engine (`xhistLoad`, Yahoo range max once a day) → message `xhist`, shared as `live/xhist` and in `snapshot.json`.
  - Test without the engine: `node tools/brain_smoke.js`. Not yet seen with real data.
- **v43 (PR 1): official macro.** `collector.mjs` reads BLS (CPI, payrolls, unemployment, JOLTS; optional free key `blsKey`), BEA (GDP, PCE prices, real PCE; free key `beaKey`, without it FRED), ECB Data Portal (DFR, €STR, AAA 2y/10y, M3, balance sheet) and Eurostat (HICP from `prc_hicp_minr` with its published annual rates, unemployment, GDP, industry, EC sentiment; PMIs are proprietary). One schema per record (id, rg, src, f, u, ref, pub, v, prev, rev); vintages in `official.json`, never overwritten. Official values replace FRED for every period they cover; FRED fills older history. Euro-area series (`EA_*`, `rg:'ea'`) show in the same Macro screens through the US / EURO AREA switch (`MX.rg`, localStorage `mxrg`). Row badges BLS/BEA/ECB/ESTAT, `r` = revised, `p` = preliminary. EUR releases feed `SURP` (groups `ea_infl`, `ea_grow`). In the container, Node's fetch needs `NODE_USE_ENV_PROXY=1`, and FRED only answers curl.
- **v43 (PR 2): growth nowcasts** in Brain › TRIANGLE, Fig. 3 (divergences are now Fig. 4). Engine: Atlanta Fed GDPNow (RSS says when; then the workbook, sheets TrackingArchives, CurrentQtrEvolution and TrackRecord, read by a small built-in xlsx reader) and the NY Fed Staff Nowcast (`nowcast-history-meta-data.csv` and one csv per quarter, with the 80 % band) → `{t:'nowc'}`, `nowcast.json`, `live/nowc`. Sokovia bridge = `macro.fcst.m.gdp` (real PCE, IP, payrolls; out-of-sample vs last quarter), its history recorded on every macro run. Dispersion between the three = uncertainty; REGIME shows one line and a link.
- **v43 (PR 3): on-chain liquidity** in Machines › ON-CHAIN LIQUIDITY (`flow/chain`, `flowChain`), four questions: dollars in (DefiLlama stablecoins: total, USDT, USDC, by chain), institutions (US spot BTC/ETH ETF flows: SoSoValue with the free key `sosoKey`, Farside as fallback, which blocks the BTC table to scripts; history kept in `chain.json`), cost of leverage (Aave v3 Ethereum USDC/USDT borrow and utilisation vs SOFR), cycle (Coin Metrics community MVRV; realised cap = market cap / MVRV). Composite crypto liquidity = stablecoin net issuance + ETF flows; Brain › CROSS-ASSET shows its correlation with Fed net liquidity (`trNetLiq`) and BTC. `{t:'chain'}` → `live/chain` (`slimChain`, < 235 KB). Mnemonics CHAIN, ONCHAIN, STABLE, ETFFLOW, MVRV.
- **v44: visual QA and brand.** SOKOVIA watermark (skyline + word mark in the theme ink, alpha baked in) behind every chart: `wmCanvas`/`wmDraw` (Charts base layer `gcDraw` via `gcWM`, PNG exports) and CSS `--wm` on chart SVGs tagged `wm` by `wmTag` (a MutationObserver on `viewBox`; sparklines, `.nowm` and the world map are left out). SVG chart axes: `tickFmt` (no repeated tick labels), `axEdge` (edge dates inside), `axUnderTags` (ticks under a last-value tag hidden). Header: the clocks give way below 1440 px of header width (container query, so it also works with Look › Size). QA sweep: `node tools/qa_sweep.js <out> all all <size %> <dpr>` (12 themes × 63 screens, console errors, overflow, clipped text, blurry canvases, contrast); run it before shipping any visual change.
- **v45: research database and the edge gate** (`docs/RESEARCH.md`). `collector.mjs` records every useful event point-in-time (`rec`, `REC_T`) to `~/.terminal-geomacro/db/raw/<type>/<day>.ndjson.gz` (append only, `tk` = time known; `"rec": false` turns it off). `research/` (Python: `python -m sokoresearch compact|backfill|test|status|sql`) compacts it to Parquet with DuckDB views, backfills free history (DefiLlama, Coin Metrics, Hyperliquid, Binance, ETF flows) and tests registered hypotheses (`research/hypotheses/*.toml`) through a fixed gate: walk-forward OOS net of costs, DSR over every trial ever run (`research/registry/trials.ndjson`), PBO, bootstrap, placebo, a one-shot holdout and BH-FDR over the family. Only «promoted» findings reach the terminal, and only through the `terminal-organizer`. Use the `edge-researcher` agent for this work and run `python research/tests/test_lookahead.py` after any change to it.
  - First results (23 Dec): H2 stablecoin issuance → BTC rejected (OOS excess Sharpe 0.55, DSR 0.36, PBO 0.53); H1 funding crowding on Hyperliquid 2023+ rejected (OOS Sharpe −0.45, DSR 0.01). H2b ETF flows waits for the PC's chain.json. Binance answers 451 from the cloud container (US): run its backfill on the PC.
- **v46: Commodities and FX, institutional view** (plan in `docs/STRUCTURE.md` step 11, by `terminal-organizer`).
  - COMMODITIES gets tabs: CURVES & CARRY (Yahoo individual contracts `CLF27.NYM`… for WTI, Brent, Henry Hub, gold, silver, copper, corn, soybeans, SRW wheat → contango/backwardation, annualised roll yield, its percentile from the engine's own daily history in `cmdty.json`; plus gold against DFII10 and the dollar), INVENTORIES (EIA API v2 weekly with the free key `eiaKey` in Sources, against the same week of the last 5 years), POSITIONING (CFTC disaggregated `72hh-3qpy`: managed money, producers/merchants, swap dealers), WHO SUPPLIES (the old page). Engine `startCmdty` → `{t:'cmdty'}` → `live/cmdty` (`slimCmdty`) and `snapshot.json`.
  - FX › CARRY & VALUE adds BIS REER via FRED (`RB**BIS`, z vs 10-year mean). FX › CORRELATIONS removed (stale seed): `#fx/corr` and `CORR` → Brain › CROSS-ASSET.
  - Bonds › SUPPLY adds foreign official custody at the Fed (`WMTSECL1`, in `treas.cust`), one line in FX › DOLLAR REGIME. CFTC financial futures: one home per asset class (`cellCot(el,keys)`: Bonds TU/TY/US, Machines › CTA ES/NQ, FX › POSITIONING); Macro › liq `cot` removed, `COT` → bonds/supply.
  - Test without the engine: `node tools/cmdty_smoke.js`. Not yet seen with real data; Yahoo contract symbols, EIA ids and the CFTC codes are checked only from documentation and the CFTC API.
- **v47: agents council and final review** (`docs/council/`: proposals, ballot, votes, tally). Five agents (organizer, design, charts, improver, new `ux-inspector` in `.claude/agents/ux-inspector.md`) proposed 35 items and scored them (2×impact + frequency + safety + effort); 21 shipped.
  - Navigation: `CMDS0` is one literal (no duplicates), `CMDFN` for commands that run a function (HELP/KEYS/?, BTC/ETH, EA/US, SOKO); letter keys D/M/T/B/G; Ctrl+K and `/` focus `#cmd`, which suggests as you type and jumps only on an exact code or score ≥ 60; `?` opens the shortcuts sheet (`keysSheet`); arrow keys on `.sectabs`; old hashes `#lab #top #scan #empr` redirect. Macro shows each table once (curve and auctions → Bonds, payroll taxes → Jobs). `tools/nav_check.js` guards all of it.
  - Data status: one header chip `#mode` (`setMode`: LIVE / ENGINE OFF / PUBLIC COPY · time Madrid, coloured by age, click → Sources) replaces the red «Public copy» toast and the footer badge. `emptyState()` (`.nodata`) says what is missing (engine, free key, not in the public copy). Engine sends its own SHA in `hello` and `dbPut` stamps `ver` on shared docs; Today's `.tdbar` (`tdEngLine`) says «Engine outdated · restart» and lists missing/stale `live/*` docs; `build_snap.py --warn-missing`.
  - Today: «⧉ Copy morning note» (`tdNote`, Markdown to the clipboard, nothing posted) and, under US high-impact releases, consensus vs Sokovia forecast and the gap in σ (`tdFcLine`).
  - Dates: `perFmt` (22 Dec · Nov '26 · Q3 '26), `tmZ` (24 h with zone), `calEn` translates the curated Spanish calendar titles. Calendar: IN PROGRESS only 30 min, then RELEASED with actual vs forecast.
  - Charts: candle cache merged by time (`hlMerge`, never shrinks, refetch when stale or on gap), right-click menu and PNG bar divided by `GZ()`, `#ctb` off the canvas (Compare and Colours in the right-click menu), low-price decimals from the tick step and a price axis that widens to its labels.
  - Look: title «Sokovia Terminal · Macro» and favicon; Bloomberg amber only for active items; THEME opens Look (Shift+click cycles); Ledger contrast; Monitor reflows under 1200 px (container query); `data.json` without the unused `corr` seed.
  - Deferred by the council: editable drawings and longer history in Charts, official-schedule calendar and engine source resilience (engine work), alerts on any series, Brain in 5 tabs, menu limits (MACRO still 9), deleting the orphan views' markup, density setting.
- **v48: Brain redesign** (plan in `docs/STRUCTURE.md` (f), by `terminal-organizer`). Tabs: NETWORK (default) · TRIANGLE · TRACK RECORD · REGIME · CROSS-ASSET · RISK · MOVES & CAUSES. SCANNER merged into MOVES, MODELS → Macro › Fed `mod` (`#brain/scan`, `#brain/mods` redirect); Conclusions card and TRIANGLE Fig. 4 removed (their lines live on NETWORK). Every tab opens with `brQ` («What this answers» / «How valid»).
  - One grade for every model, `fcGrade` (A beats naive with DM p < 0.05 · B better, could be luck · C no better), used in TRIANGLE, NETWORK and TRACK RECORD.
  - NETWORK: 14 nodes (`BRN_N`), 24 textbook links (`BRN_E`) with «holds / weak / reversed lately» from 5 years of monthly changes (`brCorr`); panel: what it is, now (incl. `rulesEval` lines), history, Sokovia forecast + last print, connections, full screen.
  - TRACK RECORD: latest prints (Sokovia frozen `live` / `frozen` in the browser / `rebuilt` from the OOS path vs consensus vs first print), scorecard, forecast vs actual vs naive and rolling miss ratio for the selected model.
  - Engine: `fcRun` keeps the OOS path; `fchFrom` splits it off macro into `fchist.json` and `{t:'fchist'}` → `live/fchist` + `snapshot.json`; `fclog.json` freezes the last Sokovia value before each FF release with consensus, adds the first print and later the revised value (append only). Core PCE / PCE bridge runs on the Sokovia CPI forecast when that month's CPI is not out (`chain`, wider `se`). `avgPrev` tolerates one missing month per 6 (Oct 2025 CPI was never published).
  - Test: `node tools/brain_smoke.js` (covers NETWORK and TRACK). Track history appears once the engine restarts on v48.
- **SOKO:** the analyst drawer (◆ SOKO, Ctrl+J). It uses Groq only, model `openai/gpt-oss-120b`.
- **Engine health (18 Dec):** FRED 181 series OK. Errors: ForexFactory 429, Google News 429, GDELT, and Cboe NDX 403.
- **Shared copy of `mkt`, `gex`, `surp`:** a database document holds at most 256 KiB. `mkt` (63 series × 520 days, ~800 KB raw) is packed as [first date, day gaps, closes] and split over `live/mkt` (with `n` = parts) and `live/mkt_1…mkt_3`; `gex` numbers are rounded; `surp` is sent every minute (throttled) when it changed, not only on a new print. `gex` still needs Cboe to answer (403).
- The full changelog (v22–v37) is in the claude.ai project "TERMINAL MACRO", doc `claude/terminal-v22-bonos-fx-dots.md`.

## Daily snapshot (scheduled task «Snapshot diario», 07:47 Madrid)
A fresh cloud session runs this every morning. Only Claude can read the artifact database, so it is a Claude scheduled task, not a GitHub Action.
1. `read_file` on the artifact with `paths: ["snapshot.json"]` (it comes back as a saved file), copied to `/tmp/snap/prev.json`. If that fails, use the repo copy.
2. `db_list` slug e9c843d3-40dc-4d7e-b641-8a74f1ddda02, collection `live`, `as_file: true`, `limit: 1000`.
3. `python3 -I tools/build_snap.py <dump> /tmp/snap/snapshot.json --max-age-h 36 --prev /tmp/snap/prev.json`. Exit 2 or 3: stop, update nothing.
4. `get_artifact` for the live version, then `publish_files` with slug, that `base_version`, `mode` patch and only `snapshot.json`. Never touch other files.
5. Report in one line (Spanish): the data time in Madrid and the docs list, or why it was skipped. Do not commit the daily snapshot to the repo.
The repo's `snapshot.json` may therefore be older than the artifact's.
