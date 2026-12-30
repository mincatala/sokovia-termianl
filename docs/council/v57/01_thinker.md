# Council v57 · 01 · Critical thinker

Sources: CLAUDE.md v37-v56, `docs/STRUCTURE.md`, `docs/RESEARCH.md`, `docs/edge-board/00-recap.md`, `4-enfoque.md`. No data queried. Numbers marked (guess) are guesses. Not investment advice.

## 1. Critical review of the whole terminal

**First principles: what is the terminal for?** An edge means someone systematically loses to you. After 41 hypotheses and ~250 trials with nothing passing the gate, the research has answered the question for *public, daily, directional* data. Nobody loses to Pau there. The losers are the market makers' counterparties (H17 bounce, H21 reversal) and the people who don't hold premia (funding, VRP). The terminal is not a signal machine and won't become one. What it can do, and what nobody sells cheaply to a single researcher, is three things: (a) say **what is priced**, (b) say **how big tomorrow's move can be** (the only claims that held: F1 VIX in HAR, F3 CPI/payroll days ≈ 2-3x 2y variance, GEX → range with rank corr −0.52), and (c) keep **an honest record** of every claim it makes. Today it spreads its effort over 63 screens that mostly do none of these.

**Base rate.** My prior that a single retail researcher finds a directional edge from free daily data that survives costs: about 3 % (guess). After 41 rejections under a sound gate: about 1 % (guess). The rejections also say something about the gate: with ~250 trials booked, the DSR bar keeps rising, so a true Sharpe 0.5 idea now barely passes on 20 years of data (H40: OOS 0.55, DSR 0.71). Both readings point the same way. Stop adding directional ideas to the screen, and spend effort on risk, on what is priced, and on the record.

**Evidence of weakness (code and docs, not vibes):**
- **The terminal contradicts its own research.** H21 found the liquidation-map imbalance has the *reversed* sign: more short liquidations above means BTC goes *lower*. Yet Charts LIQ HEATMAP and the oil PLAYBOOK (`oilPlay`) use liquidation pools as *targets*. `gcOF` order-flow patterns and `oilZones` "held rate" are in-sample only. The playbook is "not tested through the gate". Pau could trade on visuals his own lab has refuted.
- **Untrustworthy by construction.** Six releases ship "not yet seen with real data": v37 forecasts, v42 Brain, v43, v46 cmdty, v51 OI, plus Yahoo symbols, EIA ids and CFTC codes "checked only from documentation". Known engine errors (ForexFactory 429, Cboe 403) leave GEX dead.
- **Single point of failure.** The engine, the recorder ("the only intraday data we will own"), the oil paper bot and the snapshot all need the MSI PC to be on. Gaps get papered over with `catch_up` replays.
- **Sprawl.** MACRO still has 9 screens against a limit of 7 (STRUCTURE step 8 is open). The orphan views and ~30 KB of Lab code are still in the markup (step 2, deferred since v47). The page is ~750 KB. Expected range is computed twice in two different ways: the Charts Monte Carlo cone (GARCH FHS) and `oilXR` (HAR).
- **Forecasts shown as if they beat the market.** H10/H11 found Polymarket better calibrated than Sokovia (Brier 0.093 vs 0.110), and the best pooled forecast puts only 10-15 % weight on Sokovia. TRIANGLE still leads with Sokovia.

**Inversion: what would make Pau stop opening it?** (1) He opens it and it's stale or empty because the engine is off. (2) Two screens disagree and he can't tell which is right. (3) He can't find the one number he wanted among 63 screens. (4) He acts on a pattern and later learns his own research had rejected it. Today the plan does all four.

**Pre-mortem (Dec 2027, it failed):**
1. The PC was off, asleep or updating for weeks. Sources broke (403/429) silently. The data was stale, Pau stopped trusting it, and he went back to TradingView and the FRED website.
2. Every version added a layer. The single 750 KB file became too fragile to change. Most screens went unopened, but upkeep ate all the time.
3. Research and the screens drifted apart. Untested overlays (liquidation targets, zones, playbook) drove paper or real decisions. A loss blamed on "the terminal" killed the habit.

**Steelman, then red team, of the board's focus ("predict size, not sign").** Steelman: size is where the information really is. Testing it gives answers in months, spends no trading trials, and is useful every day for sizing and for writing. Red team: HAR + VIX is already hard to beat, so the board's own expected gain is about +3 % QLIKE and about +0.1 Sharpe as sizing (both guesses from the board). A range band can quietly turn into a trading trigger. Verdict: adopt it as an **instrument**, not as a source of returns, and score it in public on the screen.

## 2. Three big ideas (step changes)

### BIG-1 · RISK RADAR: one expected-move engine for the whole terminal
- **What.** For about 12 assets (SPY, QQQ, 2y, 10y, DXY, EURUSD, gold, WTI, BTC, ETH, VIX, HY spread), show tomorrow's and this week's expected range. Method: HAR(1,5,22) plus implied vol where it exists (VIX, MOVE, OVX), multiplied by the event calendar (F3 ratios, shrunk) and by the GEX regime (H4 vol claim). Calibration is checked over an expanding window, and each asset gets a chip: "68 % band hit 66 % · last 120 days". Every band is frozen at the close, scored the next day and appended to a log.
- **For which decision.** "How much can this move before CPI?" Position size, where stops go, and which risk to write about in the morning note.
- **Why it beats what exists.** It is built only on the claims that passed. It replaces two range methods with one (the Charts MC cone and `oilXR` become clients of the same engine), and it feeds Today, Charts, Oil and Brain › RISK.
- **Data.** FRED VIXCLS, Yahoo `xhist`, `S.gex`, FF and the curated calendar, `fredlong`. All free and already held.
- **Effort.** L (engine `buildRanges` plus the page; the `oilXR` code is the template).
- **Risks.** Read as a signal (add the label "size, not direction"). GEX depends on Cboe (403); when it's missing, drop the factor and say so.
- **Kill criterion (fixed now).** If an asset's 68 % band misses 68 ± 6 % over 120 days, or its QLIKE does not beat VIX/HAR alone, that asset's band is hidden and marked UNCALIBRATED.

### BIG-2 · EVIDENCE LAYER: every claim carries its research status, one record for all of it
- **What.** A claim registry (`claims.json`) maps every overlay, rule and model to a status: VALIDATED (passed the gate or the DM test), REJECTED (with the H-id and one line), UNTESTED, or IN-SAMPLE. A badge (●/○/×) sits on each layer, chip and `brQ` line. Brain › TRACK RECORD becomes **RECORD**, the one place for TRIANGLE `fclog`, the RISK RADAR bands, the oil paper books, the signal register, and Pau's own scenarios. Pau writes a scenario with levels and a date, the hash chain freezes it, and it is scored against the market. That gives him a calibration curve for his own calls.
- **First principles.** The only loser he can still remove is himself: overconfidence and acting on pretty patterns (a behavioural cost).
- **Replaces.** The scattered "How valid" texts, and the in-sample "held rate" chips. Liquidation pools drop out of `oilPlay` targets, or get the × badge with "H21: sign reversed".
- **Effort.** M. Data: `research/registry`, `findings/*.md`, `fclog`, `paper_log`, `signals.ndjson`.
- **Risk.** Most of the terminal turns out to be ○ or ×. That is the point (a check against sunk cost).
- **Kill criterion.** If after 90 days Pau has logged fewer than 10 scenarios and opens RECORD less than once a week (local counter), shrink RECORD back to the forecasts only.

### BIG-3 · TRUST & DIET: a health doc, a real-data certification pass, then cut by measured use
- **What.** (a) The engine writes `live/health`: per source, last success, last error, fallback in use, and rows written. `#mode` and `tdEngLine` read it, and every module with no real data yet shows "unverified". (b) One session with the engine on, walking `qa_sweep`, turns each "not yet seen with real data" into either verified or a fixed bug list. (c) A local, private usage counter (`uiUse` in localStorage: opens per view and section, nothing sent). After 30 days, every screen with fewer than 2 opens gets merged or removed, plus STRUCTURE steps 2 and 8: MACRO 9 → 7, PROBABILITIES into MARKETS, orphans deleted.
- **Why it's a step change.** It's the difference between a terminal he trusts and one he checks against TradingView.
- **Effort.** M (engine and page). It removes code instead of adding it.
- **Owner question.** An always-on runner would end the PC dependency, but it needs an account. That is Pau's call; the council doesn't make it.
- **Kill criterion.** None for (a) and (b). For (c), Pau can veto any single cut.

## 3. Polish items
1. `oilPlay` and Charts LIQ HEATMAP labels: no liquidation pools as targets without the note "H21: imbalance predicted the opposite direction".
2. `gcOF` patterns and `oilZones` held rate: add the tag "in-sample · untested" next to the number, not only in a tooltip.
3. TRIANGLE `triCards`: consensus or market first, Sokovia second. Add a `brQ` line: "markets were better calibrated on CPI (Brier 0.093 vs 0.110)".
4. Delete the orphan markup: `v-top`, `v-scan`, `v-empr`, `flowRenderOld`, the Lab UI (`regRender`/`labGo`; keep `adf()`). STRUCTURE step 2.
5. MACRO 9 → 7 (`term` into `eco`, `hous` into `grow`, with redirects, `nav_check` green). STRUCTURE step 8.
6. SOKO drawer: every number it quotes must carry its `live/*` doc and timestamp. It refuses when the doc is older than 36 h or missing (stops made-up numbers).
7. `emptyState`: when GEX is missing because Cboe answers 403, say exactly that, not a generic "engine off".
8. Theme keys `thm/thm2/thm3` → `uip`, one migration (STRUCTURE step 9, if not done yet).

Bias check: sunk cost (we built 63 screens, so we keep them), narrative (the liquidation "magnets"), true but not tradable (GEX → range is a risk tool, not a trade), and a premium sold as skill (VRP, funding carry). Each of the three big ideas has a kill test fixed above.
