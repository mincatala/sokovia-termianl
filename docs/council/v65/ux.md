# v65 · UX inspector (`UX`)

Walked on 30 Dec 2026 with Playwright on the public copy (`snapshot.json`, `at` 23 Dec 11:22 UTC, 12 docs). 1600×900 and 1366×768 at 125 %, bbg and swiss; morning route, 93 words in `#cmd`, Tab/Esc, SOKO. `qa_sweep` on 11 routes × 2 themes at 125 % came back clean: 0 errors, 0 clipped, 0 overflow (only flag: the galaxy canvas, low-res on purpose). Routes render in < 35 ms.

## Summary
- The pixels are clean. The friction is in what the screens claim. **Calendar has 0 US data releases and 0 FOMC dates in the next 107 days**, and all 9 TRIANGLE cards say «date not in this week's calendar».
- In the public copy, TRIANGLE and NETWORK show **5 green «A» grades** (core PCE, claims, retail, retail ex autos, headline PCE). Model honesty and v62 say those models are C against the consensus. Cause: `consScore` needs `S.fch` (not in the public copy), so `fcGrade` falls back to the naive grade.
- Smaller breaks: **13 of 93 command words** fail, including THEME, which is the label of the header button. 7 of 50 Polymarket markets have already ended, and one of them is selected by default. Today's «→ Triangle» links open NETWORK. 27 of 63 in-scope routes are still `.nodata` (v57 UX-2 is still open).

## Proposals

### UX-1 · Official release schedule in Calendar, TRIANGLE and Today (M)
**What changes:** add a static `sched.json` built from the published 2027 schedules (BLS: CPI, Employment Situation, JOLTS, PPI; BEA: GDP, PCE; Census: retail sales; DOL claims every Thursday; the 8 FOMC meetings and minutes). `calItems` merges it under ForexFactory, and FF still supplies consensus and actuals for the current week. `triCard` then shows «next print Tue 12 Jan 14:30 Madrid» and points «Calendar ›» at that row (`#cal` plus a row highlight). The TRIANGLE tile «None this week» becomes «Next: NFP · Fri 8 Jan». Today «Next 72 h» gets the same data rows.
**Why:** Calendar is step 4 of the routine and lists only truces, elections and OPEX. Open since v47 and v57.
**Also:** date-only curated events currently get a made-up 14:30 local time (`c.hora||'14:30'`, line ~1545) and a countdown to the second 107 days out. Show «all day» and days only beyond 48 h.
**Risk:** low. It is a static file that needs a yearly rebuild. **Removes:** «date not in this week's calendar» from 9 cards.

### UX-2 · No grade without its benchmark (S)
**What changes:** in `fcGrade`, when `k` is in `CONS_K` and `consScore(k)` is null, show the naive grade muted with the label «vs naive · consensus check needs track history». Better: `fcpit.py` writes `m[k].cons` for core PCE, claims, retail and retail ex autos into `fcpit.json`. `consScore` reads `pm.cons` first.
**Why:** a visitor now sees green A cards that Model honesty contradicts.
**Risk:** none. **Removes:** 5 false «A» badges.

### UX-3 · Today's labels say what they do (S)
**What changes:** in `tdRender`, the KPI reads «divergences → Network» and card 4 reads «→ Brain · Network». Both already link to `#brain/net`, where the divergences have lived since v48. Card 1 reads «New data · last 24 h» on a first visit, when there is no `seen` mark. Card 2's title drops «last session» and shows a date only per row. The public copy shows rates only, dated 17–22 Dec.
**Why:** the first things read each morning; two point or date wrongly.
**Risk:** none.

### UX-4 · Command words a trader types (S)
**What changes:** add THEME and LOOK (open Look), STABLECOIN(S) and ETF FLOWS (→ `flow/chain`), DIVERGENCES (→ `brain/net`), SURPRISE and CONSENSUS (→ Today card 5), OPEC (→ `cmdty/supply`), ISM and PMI (→ `macro/grow`, with the toast «PMIs are proprietary · CFNAI shown»), JOBS REPORT (→ `macro/labr`), MORNING (copy morning note) to `CMDS0`/`CMDFN`; `nav_check` stays green.
**Risk:** none.

### UX-5 · Ended Polymarket markets (S)
**What changes:** in `prob/merc`, markets whose `end` is before now get an «ENDED» chip and sort last in their group. The default selection becomes the first live market.
**Why:** the page opens on «US × Iran ceasefire through Dec 25» at 91.5 % with «Closes Dec 26».
**Risk:** none.

### UX-6 · SOKO says the truth before the click (S)
**What changes:** without the engine, SOKO's greeting states «needs the desktop app · CONNECT LIVE» and greys out the four starter chips. Right now you click one and only then learn that it cannot answer. Translate the Spanish chip «¿Qué descuenta el mercado de la Fed frente a los dots?» to «What does the market price for the Fed against the dots?».
**Why:** a dead click on a header button; the chip breaks the English-interface rule.
**Risk:** none.

### UX-7 · Skip to content and focus on route change (S)
**What changes:** add a first-Tab «Skip to content» link. On every route change, `go()` focuses the view's `h2` (tabindex −1).
**Why:** on Brain › TRIANGLE, Tab passes 8 header controls and every side-menu item (more than 25 stops) before it reaches a card.
**Risk:** none.

## v57 items still open
- Idea 2 (release cockpit): not done. UX-1 is its prerequisite.
- Idea 3 (full public copy): `--warn-missing` exists, but the snapshot still holds 12 of 21 docs.
- Idea 4 (saved desks) and idea 5 (inspector, alerts on any series): not done.
- Idea 6: 12 themes and 15 font families in one Google Fonts request, still loaded whatever the font chosen.

Not seen: LIVE mode, desktop app, voice.
