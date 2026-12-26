# Swing council · organizer (04)

Checked against `index.html` / `collector.mjs` on `claude/project-thread-cxosf9` (head of PR 36), 26 Dec 2026. `nav_check`: 189 commands, 15 views, 0 failures. Menu: TODAY 3 · MACRO 7 · MARKETS 5 · PROBABILITIES 1 · ANALYSIS 4 · SETTINGS 2. Plan only, no code changed. Not investment advice.

## 1. The swing loop against the terminal

| Step | What exists (screen · function) | Missing | Noise here |
|---|---|---|---|
| 1 Regime (daily, 5 min) | Today (`tdMoves`, `tdRegimes`); Machines › SWING DASHBOARD `#flow/res` (`flowSwing`: S&P read, gamma, CTA, vol control, levels); Brain › REGIME (monthly HMM) | Breadth (% of a stock universe above its 50/200-day average); one Today line pointing to the S&P read | Monitor map layers, Brain galaxy, REGIME for daily use |
| 2 Universe and scans | Sectors › ROTATIONS (11 SPDRs vs SPY); Monitor «Swing scanner» (`onScan`: z 4h/24h, 13 Hyperliquid markets) | Any stock or UCITS universe. The engine keeps **adjusted close only** for 63 Yahoo symbols (`yahooDaily`, `MKT_SYMS`): no high/low/volume, so no ATR, gap or volume filter | The scanner's name: it lists unusual moves, not setups |
| 3 Watchlist | Charts watchlist (`gcwl`): Hyperliquid only, incl. HIP-3 stock perps (short history, guess ~1 year) | Yahoo symbols; earnings flag (data exists: `S.earn` from Nasdaq, shown only in Monitor › Companies) | — |
| 4 Setup and plan | Charts drawings, measure, price alert (`DTOOLS`); Machines › KEY LEVELS (`swingLevels`, SPX/NDX); Calendar (OPEX, F3 chip); Brain › RISK (`riskpf`) | Long/short position tool (entry/stop/target, R); size = risk € ÷ abs(entry − stop); a place to **freeze** the plan | TRIANGLE (since v62 every graded model is C against the consensus) |
| 5 Execution | None: orders by hand in IBKR. Correct: no broker keys, no orders | At most «copy bracket order as text» | — |
| 6 Open positions | Charts price alerts (HL only); RISK on a hand-typed portfolio | Open trades with distance to stop/target; heat (open risk at stops) | — |
| 7 Journal, weekly review | Edge › MY FORECASTS (`recScn`, `scnAdd`, `scnHash`, `scnVerify`, `scnScore`; localStorage `scn`, SHA-256 chain); oil books (the bot's, not Pau's) | Frozen trade plans scored in R; expectancy by setup; rule breaks | Edge GATE / LEDGER |

Finding: strong on steps 1 and 4 for the S&P and on macro context; empty on 2, 3, 6 and 7 for what Pau can swing in IBKR (US stocks, UCITS ETFs, futures).

## 2. Verdict per screen

| Screen | Verdict | Why |
|---|---|---|
| Today (D) | keep | Morning screen; gains one line: swing regime + open trades, linking to their homes |
| Monitor (F1) | keep, slim | Wire and alerts. Remove panel 5 whales (`#wh`, home `prob/ball`) and panel 8 thermometer (`#macmini`, home `macro/eco`): agreed in v57, never applied. «Swing scanner» → «Unusual moves · 24/7» |
| Calendar (F5) | keep | Absorbs Machines › FLOW CALENDAR (OPEX is in both); adds earnings for watchlist names |
| Macro › Cycle summary, Fed and curve, Liquidity and credit | keep | Weekly backdrop: policy path, credit spreads |
| Macro › Inflation, Jobs, Growth and housing, Fiscal | freeze | Release-day context; Fiscal later folds into Liquidity |
| Machines (M) | keep: home of index swing | Absorbs Brain's SYSTEMATIC POSITIONING; FLOW CALENDAR → Calendar; ON-CHAIN LIQUIDITY freeze (crypto, H2 rejected, not a mechanical flow) |
| Bonds (T) | keep | Rates drive everything; HB49 forward test lives here |
| FX (F7) | freeze | Dollar context; DASHBOARD only |
| Sectors (F4) | keep, becomes the scan home | THEORY & READING out (text into HOW TO READ); SCAN takes the slot |
| Commodities (F6) | keep CURVES, INVENTORIES, POSITIONING; freeze WHO SUPPLIES | Annual seed; map choropleth keeps it |
| OIL MODEL · PAPER | freeze | Intraday HL bot; H41, v61 rules and v3-retail refuted. Books run untouched to a fixed date (proposal 30 Jun 2027) as a discipline record |
| Polymarket (F3) | move into MARKETS, freeze | Group of one (plan step 8 pending); H10-H17, H42-H48 rejected, E3 quarantine only |
| Brain › NETWORK, REGIME, MOVES | keep | Weekly map, monthly phase, home of «what moved and why» |
| Brain › TRIANGLE | freeze | Release-day reference; no model beats the consensus |
| Brain › CROSS-ASSET | keep, minus SYSTEMATIC | Its CTA / vol control block shares Machines' inputs (`CTAP`, `VCP`): one home for forced flows |
| Brain › RISK | keep: portfolio home | Fed by open trades (change 2) |
| Edge › GATE, LEDGER, HONESTY | keep, freeze | Audit trail (v60 rule) |
| Edge › MY FORECASTS | keep → MY TRADES & FORECASTS | Journal home; takes F8 |
| Backtest (F8) | freeze, gives F8 to Edge | Descriptive event studies; keeps menu entry and `BT` |
| Charts (G) | keep | Lacks: Yahoo daily/weekly candles (stocks, ETFs, UCITS, futures), a long/short position tool, earnings markers, a scan-fed watchlist. Canvas → `charts-specialist` |
| Settings | keep | One home each |

## 3. Open fronts

**PR facts** (GitHub REST + `git merge-base`). Terminal stack `main (v50) ← 33 ← 34 ← 37 ← 36`; research stack `main ← 30 ← 31 ← 32 ← 35`; 28 and 29 on `main`. 36 is «dirty» against its base. PR 36's branch **already contains** the heads of 28, 29, 30, 31, 33, 34 and 37; it lacks 32's last 3 commits and all of 35. `main` is 170 commits / 540 files behind it; the artifact runs v62.

**Cost of 10 open PRs:** new threads start from a v50 `main` or a stack tip; a merge in the middle breaks the PRs above it; 24k-line diffs are unreviewable; the artifact-merge step is the only guard against shipping v50; and an id clash slipped in: **H41** is the oil model in `findings/` and Polymarket first-outcome overpricing in 32/35.

**Proposal:** retarget 36 to `main`, rebase if needed, merge with a merge commit (not squash). GitHub normally marks a PR merged once its head is in the base, so 28-31, 33, 34, 37 should close themselves (check each). Rename the Polymarket «H41» to a free id, merge 32's tail and 35 as archive. Pau updates the «v50» line atop CLAUDE.md. After: one open terminal PR at a time, cut from `main`.

| Front | Verdict | Why · «done» |
|---|---|---|
| Oil entries and Sentinel (PR 37) | finish, then freeze | Merged; books run to the fixed date; no new rules |
| This thread, v62 (PR 36) | finish and close | Merged; HB49 and month-end stay dated forward checks, no variants |
| Daily snapshot task | continue | Infrastructure; untouched |
| Polymarket wallets H42-H48 (35), niche Polymarket (32 tail) | stop | Archived after the id fix; E3 forward check only |
| Nomura (v58), «another level» (v57), Brain redesign, council v47 | close | Shipped; only follow-up is change 1 |
| Claude changes panel | pause | Scope unknown to me; not in the loop |
| Terminal proposals, edge board (31) | close | Replaced by this council |
| Crypto H18-H21b (30), H10 (29), Charts v51 (28) | close | Closed by the merge; HB8 gets a dated 2027 re-test only |
| Backfill on the PC | continue, narrowed | Done = daily OHLCV of the change-3 universe on the PC |
| New edge hypotheses | pause, then swing-horizon only | Done = a short registered list before any run |
| Commodities & FX institutional | finish and close | One PC check (EIA key, contract symbols, CFTC codes) |

## 4. Minimal plan (5 changes, in order)

| # | Change · home | Data · exists? | Effort | Removed |
|---|---|---|---|---|
| 1 | **Remove and move.** Monitor drops `#wh`, `#macmini`, renames the scanner; `#xa-sys` → bottom of Machines › TREND CTA (`NOMURA`/`SYS`/`RP` → `flow/cta`); FLOW CALENDAR → Calendar (`#flow/cal`, `OPEX` redirect); PROBABILITIES → MARKETS; Sectors THEORY out | All exist | S | This is the room |
| 2 | **MY TRADES & FORECASTS** in Edge › `mine` (below); F8 → `#edge/mine`; `JOURNAL`, `TRADES`, `PLAN` (free) | `scn` chain, `saveFile`, `riskpf` exist; scoring uses HL `hlc` now, Yahoo OHLC after 3 | M | Backtest's F8; RISK's second portfolio |
| 3 | **Daily OHLCV universe in the engine.** `yahooDaily` keeps o/h/l/c/v for one fixed list (~150-200 symbols, strategist's choice; guess: S&P 100, Nasdaq leaders, sector/country ETFs, the UCITS versions, main futures), once a day after the US close; scan columns computed in the engine → `{t:'swu'}` → `live/swu` (table ~25 KB); candles stay on the PC, served on demand | Yahoo API used today (close only); `S.earn` exists | M | — |
| 4 | **SCAN tab in Sectors** (`sect/scan`): close vs 20/50/200-day, relative strength vs SPY 3/6 m (pctl), ATR14 %, distance to 52-week high, next earnings, average $ volume; click → Charts, ★ → watchlist. Badge «◐ Descriptive: screener H8 and dip reversal HB11 rejected as strategies». Breadth → the Today line. `SCAN`, `SCREEN`, `SCREENER` → `sect/scan` (`#brain/scan` still → MOVES) | Change 3 | M | THEORY tab (change 1) |
| 5 | **Charts reads Yahoo daily/weekly candles** (engine `{cmd:'ydc'}` in the `hlc` shape) + long/short position tool that pre-fills a frozen plan + earnings markers, via `charts-specialist` | Change 3; `hlc` pipeline exists | M (L with intraday) | — |

**Trade journal (change 2), inside MY FORECASTS, no new screen.**
- Same append-only SHA-256 chain (`scnHash`/`scnVerify`), new kinds: `plan` {sym, side, entry, stop, target, size, risk €, setup tag, valid until, note}, then `fill`, `exit` {price, time, why}, `cancel`. Nothing is edited; a moved stop is a new record. Old scenario records keep their canonical form, so hashes still verify.
- Size helper before freezing: risk % × account ÷ abs(entry − stop), rounded to shares or contracts; warns past a heat limit Pau sets.
- Scoring walks bars after the freeze: triggered or not, stop or target first (both in one bar → stop, as in the oil catch-up; a gap through the stop fills at the open), R, MFE/MAE, fill slippage vs plan.
- Weekly review block: n, win %, average R, expectancy by setup tag and regime, rule breaks (exit without a plan, size above stated risk). Scenario Brier stays.
- Open trades feed Brain › RISK (VaR, stress, heat) and Today («Open: n · heat x % · nearest stop/target»).
- Storage: localStorage, plus an append-only `journal.ndjson` in `~/.terminal-geomacro` when the engine is on. **Never** in `live/*` or `snapshot.json` (public).
- It is the only forward record of Pau's own edge: after 50-100 frozen trades, with setups registered first, they go through the gate like any hypothesis. Kill rule as MY SCENARIOS (fewer than 10 plans in 90 days → hide).

After: 15 views, 5 groups (MACRO 7, MARKETS 6, others ≤ 4), no new view, one F-key moved.
