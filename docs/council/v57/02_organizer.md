# v57 · Organizer (`terminal-organizer`)

Checked from the code on 24 Dec 2026: `index.html` (1.2 MB, 638 functions, 14 live views), `docs/STRUCTURE.md` (a)–(i), CLAUDE.md v37–v56, `node tools/nav_check.js` (171 commands, 0 failures, 1 warning: MACRO has 9 entries, the limit is 7).

## 1. Critical review

**The terminal is built around data sources. A trader works around decisions.** Each release added a tab where its data lived (TRIANGLE, ON-CHAIN, OIL, CURVES…). No layer answers «what do I need to do this morning, and in what order». The result:

- **Six «summary» screens answer the same question («what is the state now»):** Today, Macro › Cycle summary (`eco`), Machines › SWING DASHBOARD, Bonds › SUMMARY, FX › DASHBOARD, Sectors › SUMMARY. They use three different names, and none of them points to the others.
- **Four calendars:** Calendar `#cal` (seed `D.calendario` + ForexFactory, one bare `<div id="cal">`), Today «next 72 h», Machines › FLOW CALENDAR (`flow/cal`: OpEx, VIX expiry, rebalances), and oil events (`oilEvents`: API/EIA/Baker Hughes, outside the Calendar). Auctions sit in Bonds › SUPPLY. No single place says «what is coming that can move my book».
- **Three event studies with three methods:** Backtest `#bt` (34 seed catalysts in `D.eventos`), oil `oilES` (API/EIA/BH vs normal hours), Brain › RISK stress replay (9 episodes). Validated finding **F3** (CPI/payroll days carry about 2–3× normal 2y variance, `docs/RESEARCH.md`) is shown nowhere, even though it is exactly what changes sizing on a release day.
- **Monitor repeats other screens:** panel 8 «Macro thermometer» (`#macmini`) = Macro › Thermometer; panel 5 «Polymarket whales» (`#wh`) = Probabilities › WHALES. Panel 9 «Companies» (`empMini`) is a dead loop: clicking it sets `location.hash='#empr'`, and `route()` redirects `empr` → `monitor`, so the click goes nowhere.
- **Orphan markup is still shipped:** `v-top`, `v-scan`, `v-empr` (plus `SECT.scan`, `SECT.empr`). The Lab code still reads `localStorage 'lab'` (l.1873). STRUCTURE step 2 / ORG-5 has been deferred since v47.
- **The menu is over its limits:** MACRO has 9 entries (step 8 deferred twice). PROBABILITIES is a group with a single entry. The F-bar mixes F1–F8 with the letters D/M/T/B/G across 13 slots, with no rule a new user can guess.
- **Reading text is placed as navigation:** Bonds › HOW TO READ (`guide`) and Sectors › THEORY & READING (`teo`) are full tabs. Everywhere else, reading help is a `brQ` line or a `<details>`.
- **Settings are split across three places and 30 keys:** `thm/thm2/thm3` plus `uip` for theme (step 9 deferred), dead keys (`lab`, `studio` next to `gc`), and per-feature keys (`olov`, `oltf`, `olal`, `olais`) with no reset per area.
- **Trust signals differ from screen to screen:** `brQ` «How valid» exists on Brain and on two Machines tabs only. Sectors, Bonds › TRADE BY CYCLE and FX › DASHBOARD's CTA column make readings without saying whether we have tested them.

## 2. Big ideas (max 3)

### BIG-1 · The terminal follows a daily routine: one route, every number in one home
*What.* Today becomes the **morning routine** in five fixed steps, each one row deep with one link to the single home:
① Data status (`#mode`, `tdEngLine`) → ② What printed vs Sokovia vs consensus (`tdFcLine`, TRACK) → ③ What moved, in σ (Brain MOVES) → ④ What is next and how big (BIG-2) → ⑤ My book: VaR, event exposure, stress (`riskpf`, Brain › RISK).
The five per-view summaries stop being summaries:
- Bonds/Sectors/FX/Machines `res` tabs keep only what is unique to them (levels, tables).
- Their «state now» KPIs move into Today step ③ as one cross-asset strip.
- They are renamed SUMMARY consistently.

Menu becomes **5 groups**:
- TODAY: Today, Calendar, Map & news
- MACRO: 7
- MARKETS: Bonds, FX, Commodities, Equities (Sectors), Machines, Probabilities
- ANALYSIS: Brain, Charts
- SETTINGS

*For whom / decision.* Pau every morning: «what changed, what is next, am I exposed». *Why better.* Today already exists and has the parts (`tdNote`, `tdFcLine`, `.tdbar`). This orders them and removes the five half-copies. *Data.* All existing. *Effort.* M. *Risk.* Today gets too long, so cap it at one row per step plus links. *Removes.* Monitor panels 8 and 5, the PROBABILITIES group, KPI duplicates in four `res` tabs, and the Calendar F5 bare page as a separate idea (see BIG-2).

### BIG-2 · One event spine: Calendar answers «what is coming, how big it usually is, and how big it is for me»
*What.* One event model `EV[]` merges ForexFactory releases, the official BLS/BEA/ECB schedule (deferred engine item), FOMC, Treasury auctions (`treas`), OpEx/VIX expiry/rebalances (`flow/cal`), oil weekly events (`oilEvents`, already holiday-shifted), and the seed catalysts. One Calendar view with three columns per event:
- consensus · Sokovia (`triCards` grade)
- **typical move**: one method for every asset, the `oilES` approach generalised; F3 for CPI/payrolls on 2y; Backtest reaction for geopolitical catalysts
- **your book's exposure** (`riskpf` betas × typical move)

The same `EV` feeds Today ④, oil chart flags, Charts event flags and SOKO.
*Why better.* It replaces four lists and three event-study methods with one, and it gives validated F3 its smallest real home: a column, not a screen. *Data.* Free: FF, the engine's existing Treasury and FRED feeds, BLS/BEA schedules, HL/Yahoo prices for the event study. *Effort.* L, because the official schedule is engine work. *Risk.* Event-study sizes are descriptive, so label them «typical, not a forecast». *Removes.* Machines › FLOW CALENDAR (→ Calendar filter), Backtest `#bt` as a view (→ Calendar › HISTORY tab, F8 freed), and Today's own 72-h list (it reads `EV`).

### BIG-3 · One trust grammar and one watch layer
*What.*
- (a) Every block that makes a reading carries the same `brQ` badge from one registry `BRQ`: **Tested ✓** (gate or DM, grade A/B), **Descriptive**, **Tested and refuted** (the text is then removed), or **Untested**. The source is `fcGrade` + `docs/RESEARCH.md` §7. Sectors › CYCLE, Bonds › TRADE BY CYCLE and FX's CTA column get one honestly.
- (b) A ★ on any table row (Macro series, price, curve, Sokovia gap, oil setup) pins it into a **Watch** strip in Today, with threshold alerts through the existing Monitor «Alerts» panel and desktop notifications (`desktop` capability already declared). This is the deferred «alerts on any series».

*Why better.* A daily user mostly needs two things: «can I trust this number» and «tell me when it matters». Both exist today in fragments (`olal`, Monitor alerts, `brQ` on 9 tabs). *Effort.* M (a S, b M). *Risk.* Alert noise, so cap the number and require a threshold. *Removes.* Feature-specific alert code (`olal` folded in) and any claim whose test failed.

## 3. Polish (max 8)

1. **Delete orphans** (ORG-5): the `v-top`, `v-scan` and `v-empr` sections, `SECT.scan/empr`, the Lab UI and its `localStorage 'lab'` read. Keep the shared renderers (`empMini`, news). Redirects stay in `route()`.
2. **Fix the dead click on Monitor › Companies:** in `empMini`, `#empmini` click → `#empr` loops back to Monitor. Point it to Charts on the focus ticker (`gcSet`), or remove the handler.
3. **MACRO 9 → 7** (step 8): Thermometer becomes cell `term` of `eco`, and Housing a cell of `grow`. `#macro/term`, `TERM`, `HOUS` redirect, `SCRK`, digit keys and `SIDE_MX` stay in step, and `nav_check` turns the menu-limit warning into a failure.
4. **Monitor de-dup:** remove panel 8 (`#macmini`, its home is Macro) and panel 5 (`#wh`, its home is Probabilities › WHALES). Whale alerts stay in panel 7. Map, wire, Markets 24/7, Swing scanner and blocks get the space.
5. **Reading tabs out of navigation:** Bonds › HOW TO READ (`guide`) and Sectors › THEORY & READING (`teo`) become `<details>` under their sections. `#bonds/guide` and `#sect/teo` redirect. Bonds goes from 7 to 6 tabs, Sectors from 7 to 6.
6. **One name for the first tab:** `SECT` labels SWING DASHBOARD / DASHBOARD / SUMMARY become SUMMARY everywhere, and the side label «Machines · swing flows» becomes «Machines». Keys (`res`) stay, so hashes don't change.
7. **One settings home** (step 9): migrate `thm/thm2/thm3` into `uip` once and drop the dead keys (`lab`, `studio` if unused). Add a «Reset this area» per prefix (`ol*`, `gc*`, `mx*`, `tri*`) in Look.
8. **F-bar rule:** the F-keys follow the menu groups in order, and the letters D/M/T/B/G stay as accelerators but are not shown as separate slots. 13 slots become about 9, so the bar fits under 1440 px. `keysSheet` lists both.

All proposals keep the three navigation layers in step, keep old hashes and mnemonics redirected, and are checked with `node tools/nav_check.js` + `qa_sweep.js`. No investment advice: event sizes are typical moves, scenarios with levels only.
