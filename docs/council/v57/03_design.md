# Council v57 · 03 design-director

25 Dec 2026, on v56. Screens checked at 1600×900, Bloomberg theme (the default), public copy (no engine): Today, Macro › Cycle, Brain › Network, Charts (`#studio`) and Commodities › Oil. I also checked Macro in Ledger. There were no console errors. The shots are in `/tmp/v57d/*.jpg` and are not committed.

## 1 · Critical review (evidence)

1. **Twelve themes, no identity.** `THEMES` has 12 entries: bbg, sok, nomura, graphite, phosphor, ledger, aurora, obsidian, swiss, cockpit, frost and frostd. `FONTS` adds 7 font sets. These are the round-1 and round-2 proposals shipped as options, not one picked direction. Each `sty-*` carries 67-82 rules, `index.html` has **1,043 `!important`** and **1,178 hex literals**, and the token pass (roadmap #1) never happened. Bloomberg is still the default, so the product looks like a Bloomberg homage with a red logo.
2. **Two type systems on one screen.** Page titles are uppercase (`TODAY · WHAT CHANGED`, `ECO · CYCLE DASHBOARD`) and the Macro subtitle is uppercase too, while the menu and card headers use sentence case. The side menu children are uppercase (`CURVES & CARRY`, `NETWORK`) under sentence-case parents. The title "ECO · Cycle dashboard" does not match the menu label "Cycle summary". The stylesheet uses **18 font sizes** (8, 9, 9.5, 10, 10.5 … 24 px), and there are 34 rules at 10 px.
3. **Colour means two things in one panel.** In Today, card 1 colours Δ by economic meaning (`rcls(r.d,s.r)`), so nominal GDP +493 shows red. Card 2, right beside it, colours by direction: mortgage −8 bp is red. There is no legend for either. The Macro surprise bars are red when positive.
4. **Accents compete in the header.** It has a green `#go` (`background:var(--up)`), an amber-bordered `#mode` chip, an amber `◆ SOKO`, and yellow F-keys in the menu. Up-green used as a button colour weakens its meaning.
5. **12-hour clocks.** `clocks()`, `hms` and `hm` use `en-US`, so the header shows "12:27:52 AM" and Today › Next 72 h shows "24 THU 11:30 PM". This breaks the v47 rule (`tmZ`, 24 h) and costs about 60 px of header width.
6. **The first visit is mostly empty.** Charts shows a black canvas with one grey sentence in the top-left corner. Oil shows a 680 px dashed box on an empty page. In Brain the central node "Regime" shows "—" and the default panel says "No data yet". The public copy has 63 daily series × 520 days (`mkt`) that Charts never uses.
7. **Fonts are heavy and the defaults go unused.** One Google Fonts request loads 16 families (Montserrat … Inter Tight) on every load, but the default is Segoe UI (`f-sys`).
8. **Charts and Oil look like one product. The rest of the page looks like another.** v55 gave Charts the oil-chart format (header band, axis tags, footer). The SVG charts in Macro and Brain still use the older style.

## 2 · Big ideas

### A · One Sokovia look: two themes, one token sheet, one component kit (L)
**What.** Collapse 12 themes and 7 font sets into **Sokovia Dark** (the default: graphite-black, one accent, brand red `#b32d2f` only for the mark and alerts) and **Sokovia Paper** (Ledger refined, prints well). Keep **Classic** (today's bbg) as a legacy option for Pau. The setup has five parts:
- One token sheet: `--bg --pn --hd --ln --ink --ink2 --mu --amb --up --dn --sel --brand --fm --fs --r`.
- A 6-step type scale: `--t-xs` 11, `--t-sm` 12, `--t-md` 13, `--t-lg` 15, `--t-xl` 18, `--t-kpi` 26.
- A density token `--row` with three values: 18, 24 and 28 px, picked in Look. This was deferred in v47.
- One component kit: `.ph` (panel header), `.kpi`, `.tbl`, `.tabs`, `.btn`, `.pill`, `.nodata`, `.loading` and `.needs-engine`.
- Hard-coded colours go to tokens screen by screen, with qa_sweep contrast as the gate.

**Who / decision.** Every visitor, and especially a buyer seeing the product for the first time. It has to look like Sokovia, not like a copy.

**Why it beats today.** Today 12 half-finished themes have to be maintained, and the 1,043 `!important` show it. With this, one change in the kit fixes every screen.

**Removes.** 9 `sty-*` blocks (about 700 rules), 5 font sets and 14 Google families.

**Risks.** Pau loses themes he may like (Classic stays). The work is wide, so it should ship in 3 PRs: tokens, then the kit, then the theme switch. Charts tokens go to `charts-specialist`.

### B · One command palette and saved desks (M, with `terminal-organizer`)
**What.** Merge `#sd-q` ("Search everything") and `#cmd` ("Function… GO") into one **Ctrl+K palette**. It opens as an overlay and groups results as Screens · Series · Symbols · Commands · Settings, each with its key hint and a last-value preview. Add **three desks** (Morning · Macro desk · Trading). Each desk is a saved state: screen + tab + Macro region + Charts symbol/interval + Look density, in localStorage `desk`, cycled with Ctrl+1/2/3. VOICE, THEME and SRC leave the header and move into the palette.

**Who / decision.** A daily user who moves from the morning read to the trading view and back.

**Why it beats today.** Today there are two boxes, a green GO and four header buttons. Pros expect one keyboard entry point, and saved layouts are standard in LSEG Workspace and Koyfin.

**Data.** None new. It reuses `CMDS0`/`CMDFN` and the `nav_check` registry.

**Risks.** It must keep every mnemonic and `nav_check` must stay green. The desks must not turn into a layout builder (no new screens).

### C · Evidence cards and the Sokovia Brief (M)
**What.** Use one component, the **claim card**, for every sentence the terminal states: Brain `Now` chips, `brQ`, Today divergences, TRIANGLE corners, the Oil context and SOKO answers. A card has five parts:
- the statement
- the number
- the grade (`fcGrade`) or "data only"
- the source and as-of time
- a link to the chart

SOKO answers must cite `live/*` docs the same way. This is the pattern Bloomberg's ASKB (Feb 2026) uses: annotated output with attribution. «⧉ Copy morning note» then becomes **Sokovia Brief**: the same cards laid out in Sokovia Paper as a one-page PDF/PNG with 2-3 watermarked charts and the «Not investment advice» footer. It is saved locally with `saveFile` and nothing is posted.

**Who / decision.** Pau's morning read and the people he hands it to. Trust comes from seeing the source and the grade next to every claim.

**Why it beats today.** Claims now come in four different shapes (chips, red-bordered boxes, `brQ` bands, plain text). Graded and unvalidated sentences look the same.

**Removes.** The ad-hoc chip styles in Brain/Today and the plain-Markdown-only note (Markdown stays as one option).

**Risks.** It must not look like advice: the cards say what the data says, as scenarios with levels. A PDF needs print CSS, which depends on idea A (Paper theme).

## 3 · Polish items

| # | Where | Change |
|---|---|---|
| 1 | `clocks()`, `hms`, `hm` (l. 694-713), Today `tdcal` `toLocaleDateString(...).toUpperCase()` | `en-GB`, `hour12:false`. Today's calendar line uses `perFmt` + `tmZ` ("Thu 24 · 23:30 CET") |
| 2 | Page `h1` (Today, Macro `ECO ·`, Brain, Commodities) and the Macro question subtitle | Sentence case, `font:600 var(--t-xl) var(--fs)`. The title equals the menu label ("Cycle summary"). Subtitle `var(--mu)` 12 px, no uppercase |
| 3 | `#sd-nav` children (`CURVES & CARRY`, `NETWORK` …) | Sentence case like the parents. Uppercase only for table heads, `.sectabs` and menu group labels (TODAY, MACRO …) |
| 4 | Today card 1 `prRow` → `rcls(r.d,s.r)` vs card 2 `mvRow` | One rule: Δ coloured by direction (`--up/--dn`, works in cvd). Meaning ("inflation risk ↑") as a small `.pill` with a header tooltip that says so |
| 5 | `#go{background:var(--up)}` | Neutral button (`--hd`, ink). Green stays for "up" only. `◆ SOKO` uses `--ink` with an `--amb` border only while open |
| 6 | `emptyState()` / `.nodata` and Charts' empty-canvas line | Centred `.needs-engine`: title, one line on what it shows, a primary "How to connect" button plus a CSS skeleton of the screen. Charts: if the symbol is in `mkt` (BTC, ETH, gold, SPX), draw the daily close as a Line from the public copy, marked "Public copy · daily close". This goes to `charts-specialist` |
| 7 | Google Fonts `<link>` (16 families) | Load only the selected `FONTS` set on demand (`UIP.font`). Default Segoe UI makes no network request |
| 8 | Brain Network default panel (shows "Regime · No data yet") and `.hdr` title boxes | Open on the first node that has data. Panel title in sentence case without the boxed border. Legend line at 11 px `--ink2`, not `--mu` |

## 4 · Benchmark additions (patterns only, 25 Dec 2026)
| Reference | Pattern | Use |
|---|---|---|
| Bloomberg ASKB (beta, Feb 2026) | Answers with annotated charts and attribution to sources; saved, re-runnable workflows | Idea C: claim cards, SOKO citations, the Brief as a reusable workflow |
| LSEG Workspace / Koyfin | Saved layouts, one search for everything | Idea B |
| TradingView | Chart theme tokens | Already in Charts. Extend them to the SVG charts (idea A) |

Sources: [Markets Media · Bloomberg introduces agentic AI to the Terminal](https://www.marketsmedia.com/bloomberg-introduces-agentic-ai-to-the-terminal/), [Waters Technology · Terminal's agentic play](https://www.waterstechnology.com/emerging-technologies/7952963/bloomberg-terminals-agentic-play-shows-rapid-change-in-trading-tech), plus the sources already in `docs/DESIGN.md`.

**Order if Pau picks:** do A first, because B and C reuse its kit. Polish items 1, 2, 3, 5 and 7 are safe on their own and can go in any release.
