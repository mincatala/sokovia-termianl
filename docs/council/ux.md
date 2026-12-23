# UX inspection · round 1 (inspect only) · v46 · 23 Dec 2026
Setup: local server, no engine, public `snapshot.json` (docs: estado, noticias, conflictos, politicas, calendario, macro, poly, sect, ecal, treas, lev, dots; it has **no** mkt, xhist, chain, cmdty, nowc, gex, surp).
Sweeps: 65 routes × {1920×1080, 1366×768} × {100 %, 125 %} × {bbg, ledger} (copy of `tools/qa_sweep.js` with the viewport as a parameter). **0 console errors, 0 page h-scroll, 0 blurry canvases** on every route. Shots: `/tmp/council/ux_shots/` (plus per-route JPEGs at 1366/125 in `/tmp/council/ux_tmp/s1366_125/`).

## (a) Bugs (route · element · fix)
**Navigation / command line**
1. Global · F-bar and side menu show the keys **D, M, T, B, G** (Today, Machines, Bonds, Brain, Charts), but no handler exists: only F1–F8 and digits are bound (`index.html` ~l.669). Pressing d/m/t/b/g does nothing. Fix: in the same keydown handler, when focus is not in an input and Charts is closed, map `{d:'today',m:'flow',t:'bonds',b:'brain',g:'studio'}`. Charts uses its own keys, so skip it while `#v-studio` is open.
2. `#cmd` · `ECO` goes to **Calendar**: `CMDS0` has `ECO:'macro/eco'` and later `ECO:'cal'`, and the second one wins. Fix: drop `ECO:'cal'`.
3. `#cmd` · `LAB`, `REG`, `REGRESION`, `OLS` → `#lab`. That view does not exist, so the page silently shows Map & news. The search index also lists a «LAB REGRESSIONS…» screen. Fix: point them to where the lab lives now (per STRUCTURE.md), or remove them from `CMDS` and `searchIndex`.
4. `#cmd` · `SCAN` → `#scan/esc` and `TOP`/`NEWS` → monitor. `empr/*`, `scan/*` and `top` are not in `VIEWS`, so they all fall back to Map & news with no notice. Keeping old hashes working is fine, but `SCAN` should go to `brain/scan`.
5. `#cmd` · `DISPA` → `#flow/disp`. That section does not exist, so it silently shows SWING DASHBOARD. Fix: `sect/disp` or remove it.
6. `#cmd` placeholder says «MACRO, INFL, PROB, **ERN, NVDA**, WTI…» and the unknown-command toast says «Try … BALL, **ERN, TOP, SCAN**, a ticker (**NVDA**)». Actual results: ERN → *10-year yield · Australia*, NVDA → *Macro · Fed and curve*, SCAN → Map. Fix: change the placeholder and toast to commands that work (MACRO, INFL, CPI, 10Y, WTI, PROB, REGIME, G BTC).
7. Fuzzy jump is too loose: `#cmd` acts on any score ≥ 25, which includes subsequence and Levenshtein matches. Tested wrong landings:
   - `yield curve` → Commodities
   - `EURUSD` → Commodities
   - `SPX` → FX
   - `S&P` → Probabilities
   - `DXY` → ECI (macro/infl)
   - `BTC` → «LAB» → Map
   - `MOVE` → Brain › MOVES (not the MOVE index)
   - `soko` → Macro › Jobs
   - `help` → Sources
   - `2s10s` → unknown

   Fix: jump only at score ≥ 60, otherwise open the suggestion list (UX-1). Add aliases: `CURVE/YIELD CURVE→bonds/curve`, `2S10S→bonds/curve`, `SPX/SPY/S&P→sect/res`, `DXY→fx/regime`, `EURUSD→fx/res`, `BTC/ETH→studio` (HL), `HELP→bonds/guide or src`.
8. `#sd-q` side search · `cpi` lists **Apparel** first, Headline CPI second (ties are sorted by id). Fix: tie-break by `M[id].a` importance, or put headline/core first. `btc` → LAB, Inflation, Jobs (noise from subsequence matches, and the HL list is empty without the engine).
9. Sidebar · «Brain (scanner)» is an old label: Brain now holds TRIANGLE, REGIME, CROSS-ASSET, RISK… Fix: «Brain · triangle, regime, risk» or just «Brain».

**Data states / empty boxes**
10. Every empty state says «…arrive with the desktop app (**CONNECT LIVE**)», but `#go` is hidden outside the desktop app, so a web visitor has nothing to press. Affected routes:
    - cmdty/curve, inv, pos
    - fx/res, rates
    - flow/*, flow/chain
    - studio
    - brain/risk
    - monitor companies

    Fix: one shared helper `noData(what, need)` that names the requirement (desktop engine / free key in Sources / not in the public copy) and adds a link to `#src`.
11. brain/risk · Fig. 1 and Fig. 2 are titled but empty (~170 px blank). The only text is «Daily data is missing for some of these markets», which does not say which ones. Fix: list the markets that are missing; collapse the empty figures into one line.
12. monitor · panels 4 SWING SCANNER and 6 HYPERLIQUID BLOCKS are blank boxes with no text. Fix: add one line, «Needs the engine (Hyperliquid stream) — not in the public copy».
13. sect/ciclo and sect/tip · the OVERHEATING and STAGFLATION columns are all «—» with no reason given (probably no months in those phases with the current classification). Fix: column note «no months in this phase since 1999» or hide the empty columns.
14. cal · past releases keep showing a big orange **IN PROGRESS** (13 of 43 rows, some from 07:00 that morning). `calTick` treats every `ms<=0` as in progress. Fix: «IN PROGRESS» only for `-30 min < ms ≤ 0`; after that show «RELEASED» plus `real` when known, dimmed, and move them under the upcoming rows.
15. backtest · Gold and S&P 500 at +1D and +5D show «—» with no reason. «-0.0%» is printed. VIX rising is coloured green. Fix: footnote (daily data not available for those years); format −0.0 as 0.0; invert the colour for VIX, as for risk series.

**Reading**
16. Today and macro tables · quarter shown as **«T3 26»** (Spanish *trimestre*) in an English UI (`'T'+…` at l.976 and l.1037). Fix: `'Q'`.
17. macro/eco and Today · the PER. column mixes «DEC 22» (= 22 Dec, daily) and «NOV 26» (= Nov 2026, monthly). That is ambiguous: «DEC 26» on Recession prob. reads like a future day. Fix: daily as `22 Dec`, monthly as `Nov '26`, quarterly as `Q3 '26` (Bloomberg ECO shows the period, «Nov», apart from the release date).
18. cal and brain/tri · times like «WED, DEC 23 01:30 PM» are browser-local, with no zone shown. At UTC that is 8:30 ET, which confuses next to the MAD/NY header clocks. Fix: add the zone («13:30 UTC» or the user's chosen zone) and use 24 h, like the clocks' locale.
19. cal and Today «Next 72 h» · event «**PCE y PIB de EE. UU.**» is Spanish (curated calendar data). Fix: translate `calendario` titles at build time, or map them.
20. Today · window line repeats the time: «app copy Dec 23, 11:22 AM · Dec 23, 11:22 AM». The «5 daily/weekly series late…» line is cut off with an ellipsis and has no way to see the full text. Fix: drop the duplicate; add a title/tooltip or make it a link to src.
21. Look modal · on the selected theme and font cards (orange background) the description text is light blue/grey on orange, about 1.3:1 contrast, unreadable. Descriptions are in ALL CAPS. Fix: selected card text in `--bg` ink; sentence case for descriptions.
22. ledger theme · side-menu group arrows `span.tw ▸` contrast 1.2–2.3, sect tables `span.mu.sm` hit-rate figures 1.3:1, prob/merc table rows 1.1:1 (flagged by the sweep). Fix: `--mu` on ledger panels at least 4.5:1.

**Layout at 1366 px / 125 %**
23. monitor at 1366×768 and 125 %: the MAP column shrinks to ~150 px. The news overlay covers the map, and panels 5 and 6 are cut to «POLYM…» and «HYPERL…». Fix: below ~1200 CSS px of content, stack the map full width over the news column (grid-template change only).
24. macro/eco at 1366 / 125 % · the table's last column (Δ / PCTL) is cut at the right edge of the table pane. macro/fisc `mb-mod>text` sticks out at r=1430. sect/ciclo and sect/val tables overflow to 1390–1412 px (SLOWDOWN column cut). Fix: `overflow-x:auto` on those panes, or let the table shrink (names ellipsis).
25. Header at 1366 / 125 % · the `#cmd` placeholder is clipped («…WTI… then E»). Today's 1366/125 table wraps PER. into two lines («NOV / 26»). Fix: shorter placeholder; `white-space:nowrap` on the PER. cells.

**Controls**
26. Header · «HOURLY LAYER» / «DAILY DATA» (`#mode`) looks like a button (bordered, same row as VOICE/THEME) but has no click, cursor or title. Footer «○ DAILY COPY» says the same thing a second time. Fix: make it the data-status chip from UX-2 (click → src), or style it as plain text.
27. Toast «Public copy · Data as of…» shows on every load as a large **red** (`--dn`) box for ~12 s over the bottom-right content, which on Today is the Alerts and Next-72h panels. Red reads as an error. Fix: neutral/amber info style, about 5 s, and once per session (sessionStorage), because UX-2 shows the same information permanently.
28. Header THEME button cycles blindly to the next of 12 themes, and the change applies to the whole page. Fix: open the Look modal at THEME (one click, the picker can be seen), or keep cycling but with Shift+click.
29. Tabs (`.sectabs`) · ArrowLeft/Right do nothing on a focused tab; only Tab moves. Fix: roving tabindex with arrows (WAI-ARIA tabs pattern). The focus ring (2 px yellow outline) is good.

## (b) Ranked improvements (pain × frequency ÷ effort)
**UX-1 · One command line with live suggestions (merge `#cmd` and `#sd-q` behaviour)** — S/M
- Change: give `#cmd` the same dropdown as `#sd-q` (reuse `fuzzy()` and the arrow/Enter/Esc handlers), with each row showing name · type · destination. Enter takes the highlighted row; an exact `CMDS` code still wins. Never jump below score 60.
- Benefit: no more silent wrong landings (bug 7), and commands can be found without memorising them.
- Pro tools: Bloomberg's command line autocompletes functions and securities as you type; Koyfin's command bar (`/` or typing) suggests tickers, screens and functions in one list ([Koyfin help](https://koyfin.com/help/command-bar-search)).

**UX-2 · Permanent data-status chip instead of a red toast and two badges** — S
- Change: replace `#mode`, the footer «DAILY COPY» and the startup toast with one header chip: `● LIVE` / `PUBLIC COPY · 23 Dec 11:22 Madrid` / `ENGINE OFF`. Colour by age. Click → `#src`, whose first lines say what the visitor has and what they lack.
- Benefit: the first question, «how fresh is this?», is always answered, and nothing covers content.
- Pro tools: TradingView and LSEG Workspace show a market or connection status dot with a delayed/real-time tag next to the symbol, not a popup.

**UX-3 · Standard empty state** — S
- Change: one helper used by all of bugs 10–13: icon + «Needs the desktop engine · not in the public copy» or «Needs a free key: EIA (Sources)» + a link. Collapse empty figures.
- Benefit: no blank boxes; the user knows whether to wait, add a key, or ignore.
- Pro tools: Koyfin and OpenBB widgets show «No data available for this item» plus a reason or source, inside the widget frame.

**UX-4 · Fix the dead and misleading commands** — S
- Change: bugs 1–6 and 9. Bind D/M/T/B/G, de-duplicate ECO, repoint LAB/SCAN/DISPA, update the placeholder, toast and side label. Add a test in `qa_sweep` that every `CMDS` value resolves to an existing `VIEWS` entry and section.
- Benefit: every advertised key and command works.
- Pro tools: Bloomberg lists each function's mnemonic with its description (HELP / function search) and never shows a dead code.

**UX-5 · Calendar states: upcoming, live, released** — S
- Change: bug 14 plus a «real vs forecast» surprise tag on released rows. Past rows dimmed and collapsible. Time zone in the header of the list.
- Benefit: the calendar is readable after the morning prints.
- Pro tools: Investing.com and the TradingView economic calendar fill an Actual column (coloured vs forecast) once released and keep upcoming rows with a countdown ([TradingView](https://www.tradingview.com/support/solutions/43000759911-economic-calendar-track-all-major-market-events/)).

**UX-6 · Unambiguous periods and times** — S
- Change: bugs 16–18. One `perFmt(freq, date)` (`22 Dec` · `Nov '26` · `Q3 '26`) and one `tmFmt` with the zone, used by Today, Macro tables, Brain › TRIANGLE and Calendar.
- Benefit: removes misreading of dates on the most-used screens.
- Pro tools: Bloomberg ECO separates «Period» (Nov) from release date/time, with the time in the user's chosen zone.

**UX-7 · Responsive Map & news at laptop sizes** — M
- Change: bug 23. A grid breakpoint by container width (the header already uses a container query): 2 columns below 1200 px, map on top. Also the bug 24 table overflow fixes.
- Benefit: the most common laptop setup (1366 or 1536 px at 125 %) stops breaking the F1 screen.
- Pro tools: TradingView and Koyfin dashboards reflow widgets into fewer columns at narrow widths instead of shrinking them.

**UX-8 · Light-theme contrast and Look modal** — S
- Change: bugs 21 and 22. Muted text on ledger and the light themes ≥ 4.5:1, selected-card text readable, sentence-case descriptions. THEME button opens the picker (bug 28).
- Benefit: legible in daylight and print; theme changes are no longer a blind click.
- Pro tools: WCAG AA 4.5:1 for body text; VS Code and Koyfin open a theme picker with a live preview rather than cycling.

**UX-9 · Keyboard tabs and Esc everywhere** — S
- Change: bug 29. Arrows on `.sectabs` and `#mx-tabs` (Home/End too). Esc closes the open drop-downs (`#sd-r` already does). `?` opens a shortcut sheet built from `SIDE` and `CMDS`, which is mostly there already.
- Benefit: keyboard-first users (the Bloomberg-style audience) can move without the mouse.
- Pro tools: the WAI-ARIA tabs pattern; TradingView and GitHub show a «?» or Ctrl+/ shortcut overlay.

**UX-10 · Search ranking by importance** — S
- Change: bug 8. Tie-break `fuzzy()` by series importance (headline and core first, then components), and drop subsequence matches for queries under 4 letters. Recent picks first, from a localStorage list.
- Benefit: `cpi`, `gdp` and `10y` return the series a trader means first.
- Pro tools: Koyfin and FactSet search rank by popularity and recent usage, not alphabetically.

Not changed, by design: round 1 is inspect only. No repo file was edited; the temporary sweep copy is in `/tmp/council/ux_tmp/`.
