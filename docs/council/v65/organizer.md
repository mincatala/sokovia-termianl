# Council v65 · ORG (terminal-organizer)

**Summary**
- Navigation and errors: `nav_check` 0 failures (195 commands, 16 views, 6 groups). 59 routes at 1600×900 on the repo `snapshot.json` (23 Dec, 12 docs, no `mkt`): 0 console errors, but 22 in-scope routes are empty (FX 5/5 tabs, Machines 6/8, Commodities 4/5, Brain 4/6, Sectors 3/7).
- Shown twice: the Taylor rule twice on Macro › Fed (5.67 % both). 4 Macro models repeat Bonds tabs. Recession probability in 4 places, and NETWORK shows the curve series instead of the graded model. Monitor «Swing scanner» repeats Markets 24/7. OPEX/VIX expiry in both Calendar and Machines › FLOW CALENDAR.
- Overload: Today card 1 lists 132 «new prints» (Japan 3M interbank, hotel CPI, nominal GDP «+8.6σ» on a level). Still open from v57: no FOMC in Calendar (Nigeria's election is there), PROBABILITIES is a one-entry group.

## ORG-1 · Recession probability: one home
- **Change:** the home is TRIANGLE › POLICY «US recession within 12 months» (NY Fed probit + CFNAI logit, graded A in v49).
  - NETWORK node `recession` (`BRN_N`) reads it. Today the node shows the curve series, 18.15 % «C».
  - Macro › Growth card «Curve slope and recession probability» (`macro-modulos.json`) drops its «Recession prob. NY Fed» line for «Sokovia recession model → Brain › Triangle».
  - Table rows `(curve)` and `(C-P)` stay (data).
- **Why:** the screen shows a method its own research found loses to the base rate (term-spread logit, v49), next to the winner.
- **Effort / risk:** S / low.
- **Removes:** 1 duplicate reading in NETWORK and in the model card.

## ORG-2 · Macro models that repeat Bonds or themselves
- **Change:** delete 4 of 36 module cards and add one `MXSEC` link row «Rate models → Bonds». Search entries for these models go to `bonds/priced` and `bonds/real`.
  - fed «Balanced-approach Taylor rule»: identical to cell `taylor` on the same screen.
  - fed «Priced rate path»: same as Bonds › WHAT IS PRICED.
  - liq «Fisher decomposition of the 10-year» and «Term premium and expected path»: same as Bonds › REAL vs INFLATION.
- **Why:** Fed and Liquidity are the longest Macro pages (3,743 / 3,847 px). The same split is read twice, in different words.
- **Effort / risk:** S / low (`cellList` already prunes `mxlay`).
- **Removes:** 4 cards.

## ORG-3 · Monitor: one markets panel
- **Change:**
  - Panel 4 «Swing scanner» (`#scn`, `onScan`) merges into panel 1 Markets 24/7 (`mktRow`): add a z 4 h column and the `flags()` chips, sorted by |z 24 h|. Delete `#p-scan`.
  - Panel 5 whales (`#wh`) becomes one line «N whale trades ≥ 60 → Probabilities › Whales».
- **Why:** the same Hyperliquid rows appear twice, and the name clashes with F-bar SCANNER (stocks).
- **Effort / risk:** S / low (QA sweep at 1200 px).
- **Removes:** 1 panel and 1 duplicate list.

## ORG-4 · One event spine: Calendar absorbs Backtest; 5 menu groups
- **Change:**
  - `SECT.cal` = UPCOMING (`cal()`) · PAST REACTIONS (today's `#bt`, `bt()`/`evc()` unchanged). `#bt`, F8, BT and BACKTEST redirect to `#cal/past`.
  - Machines › FLOW CALENDAR keeps only rebalances and buybacks, plus «Expiries → Calendar».
  - FOMC and minutes rows go into `D.calendario`, dates verified at federalreserve.gov. 27 Jan 2027 is missing today.
  - Menu: ANALYSIS 5 → 4, PROBABILITIES moves into MARKETS (6), giving 5 groups. `GTAG`/`VTAG` follow.
- **Why:** «what is coming and how markets reacted last time» is one question spread over 3 screens. Backtest's 9 categories are Calendar's, and the map popups (`analog`) already join them.
- **Effort / risk:** M / medium (`nav_check` guards it).
- **Removes:** 1 view, 1 F-key, duplicate expiry rows.

## ORG-5 · One empty state per view, greyed tabs
- **Change:** `secShow` dims a tab (`.nodat`, the reason in its tooltip) when its doc is missing, using a small map `SECNEED` (fx:* → mkt, flow/gam → gex, brain/regime → macro.regime…). The view opens on the first tab with data and shows one `emptyState` line.
- **Why:** 5 FX tabs show the same box 5 times, and 22 routes look broken.
  - For the snapshot thread: `mkt` alone empties 17 routes, so check that the artifact copy has it.
- **Effort / risk:** S-M / low.
- **Removes:** about 20 repeated empty blocks.

## ORG-6 · Today card 1: headline prints first
- **Change:** `tdPrints` by default shows only series with a Macro strip or a TRIANGLE model (about 25), with «Show all 132». `vs trend σ` only on rates of change; level series show «—».
- **Why:** the morning screen opens on nominal GDP +8.6σ, federal debt and Japan's interbank rate.
- **Effort / risk:** S / low.
- **Removes:** noise, not data.

## ORG-7 · TRIANGLE: consensus first where the model is C
- **Change:** in `triCard`, when `fcGradeCons` = C, the big number is the consensus (or the last print), with a small line «Sokovia −0.19 % · × C, no better than consensus». Cards sorted A → C.
- **Why:** «the consensus is the yardstick» (v62) and only validated signals go in Brain. All 4 first-print models are C (Edge › Model honesty), yet they are the largest numbers on the screen.
- **Effort / risk:** S / medium (owner taste: ask Pau).
- **Removes:** prominence of refuted readings.

**v57 deferred, status**
- Idea 2 (event cockpit): partly ORG-4.
- Idea 3 (always full): ORG-5 + snapshot note.
- Idea 4 (routine): ORG-6 + 5 groups.
- Idea 5 (inspector/alerts): open, L.
- Idea 6 and the single font load (2 `fonts.googleapis` references remain): design.
- FOMC: ORG-4.
