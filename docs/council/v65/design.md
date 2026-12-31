# Council v65 · DES (design-director)

30 Dec, live v64, 1600×900, public copy, Bloomberg + Ledger, 12 screens, 0 console errors. Numbers from computed styles of visible text (Playwright).

## Summary
1. v57 visual items still open: **12 themes, 7 font sets, 16 Google families loaded every visit**; **1,046 `!important`, 999 of them in the 9 `body.sty-*` blocks**; 1,170 hex literals; no density setting; no `@media print`.
2. Data is read at 10.5 px: Macro › Cycle **394 of 534 text nodes < 11 px**, Monitor 77, Today 61; 33 px sizes in `font:` rules.
3. Amber («only for active») colours **27-43 elements per screen**, plus 21 yellow F-keys everywhere; red borders on plain claims; Macro draws positive surprises red.

## Proposals

**DES-1 · Three themes, fonts on demand, a print sheet (M)**
- **What:**
  - `THEMES` keeps Bloomberg (default), Ledger (light) and one dark theme Pau picks. The other `sty-*` blocks go.
  - `FONTS` keeps Market plus the fonts of the kept themes.
  - The Google `<link>` becomes `fontLoad(UIP.font)`, so the default theme makes no font request.
  - Ledger gets `@media print`: no menu or header, A4, «Not investment advice» footer.
  - `UIP` maps a removed theme to `bbg`.
- **Why:** about 880 fewer `!important` and about 600 fewer rules. 16 fewer downloads on the first visit. Every change is tested in 3 themes, not 12.
- **Risk:** Pau loses themes, so he picks which stay. Run qa_sweep.
- **Removes:** 9 theme blocks, 5 font sets.

**DES-2 · Type floor of 11 px, 6-step scale (M)**
- **What:**
  - Tokens `--t-xs 11 · --t-sm 12 · --t-md 13 · --t-lg 15 · --t-xl 18 · --t-kpi 26`.
  - Macro `.mx td/th`, side menu, tabs, `#mode` and header buttons go to 11-12 px.
  - 10 px stays only for SVG axes and sparkline/PCTL cells.
- **Why:** 74 % of Pau's most-read screen is under the minimum. 33 sizes become 6.
- **Risk:** the Macro table loses about 2 rows at 900 px. DES-3 gives them back.

**DES-3 · Density setting, deferred since v47 (S-M)**
- **What:** one `--row` token in Look › Size: compact 18, standard 22 (today), comfortable 26. It sets the height of `td`, `.sd-nav a` and `.sectabs`, stored in `UIP.dens`.
- **Why:** compact keeps today's row count with DES-2's larger type. Comfortable suits a laptop or a demo.
- **Risk:** low. Check with the qa_sweep clip detector.

**DES-4 · Colour budget: amber = active, red = down or alert (S)**
- **What:**
  - F-key letters in `#sd-nav` become `--mu`; `?` teaches them.
  - Monitor's numbered panel boxes become `--mu`.
  - The Macro group header row and «+ CELL · TEMPLATES» become neutral.
  - TRIANGLE «Market +1.6 moves» becomes `--ink`. Amber stays as Sokovia's dot.
  - Brain «Now» chips get a neutral border.
  - Today's KPI band and surprise tile use `--pn`, not `--sel`.
  - Macro surprise bars are coloured by direction, with a legend, as in Today card 1.
- **Why:** with up to 43 amber items on a screen, the active tab is lost. Red on a neutral sentence reads as an alarm.
- **Risk:** low. CSS plus a few templates; the cvd mode is untouched.

**DES-5 · One case rule, and Ledger's «Fig. 1: 1 ·» (S-M)**
- **What:**
  - Sentence case for page titles, menu children and panel headers. Uppercase only for `.sectabs`, table heads and menu group labels.
  - Title = menu label («Cycle summary», not «ECO · CYCLE SUMMARY»).
  - Drop the `toUpperCase()` calls on titles (70 in the script).
  - Ledger adds a `.fig::before` counter to headings already numbered «1 ·». Drop one of the two.
- **Why:** v57 polish items #2 and #3 never shipped. Commodities shows three case styles at once (title, tabs, menu children).
- **Risk:** low. Check `nav_check`.

**DES-6 · Empty states that look finished (M)**
- **What:**
  - `emptyState()` becomes one full-width component: title, what the screen shows, data as-of, «How to connect» and a light CSS skeleton.
  - A tab whose cells are all empty shows one state. Today Commodities › Curves shows two 680 px dashed boxes on a blank page, and Monitor shows three.
  - Brain nodes without data (Regime, Equities, Crypto «—») are dashed and dimmed, with a «not in the public copy» tooltip.
- **Why:** a visitor sees dashed boxes on half the screens. The header chip already says the copy is from 23 Dec.
- **Risk:** low; no data change.
- **Removes:** repeated per-cell engine boxes.

**DES-7 · One date format, language tag on Monitor (S)**
- **What:**
  - Monitor news «18/12 13:00», Polymarket whales «22/12 19:12» and Brain «Next 2026-12» go through `perFmt`/`hm`, giving «18 Dec 13:00» and «Dec '26».
  - Curated news and the map headline arrive in Spanish («Domingo sin cotización…»). They get a small «ES» tag; the feed is a scheduled task, so leave it alone.
- **Why:** these are the visible breaks of the English and date rules on the second screen a visitor opens.
- **Risk:** none.

## v57 deferred: status
| Item | Status |
|---|---|
| Idea 6, one look | not started |
| Load only the selected font | open |
| Density | open |
| Title/menu case | open |
| Δ colour rule on Today | done |
| Neutral GO | done |
| 24 h clocks | done |
| Brain opens on a node with data | done |

Charts is out of scope.
