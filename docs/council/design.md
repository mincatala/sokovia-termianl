# Council round 1 · design-director (23 Dec 2026, main v46)

Looked at: qa_sweep `bbg,ledger` × today, macro/eco, brain/tri, cmdty/curve, fx/res (1920×1040) + Charts at 1600×900
(`/tmp/council/qa_design/*.jpg`, `res.json`). 0 console errors, 0 overflow, 0 clipped, 0 blurry canvases.
Contrast failures: bbg Today `today-body>i "⚑"` 1.48:1; ledger side menu `#sd-nav span.tw "▸"` 1.6–2.3:1 on every screen.

## DESIGN.md roadmap status
| # | Item | State |
|---|---|---|
| 1 | Tokens / hard-coded colours | PENDING: ~1037 hex literals in index.html; top: `color:#fff` 37, `color:#000` 33, `background:#000` 24, `background:#fff` 21, `#fb8b1e` 9, `#b32d2f` 9 |
| 2 | Theme = variables + structural rules | DONE-ish (12 themes in THEMES incl. Ledger, Graphite…); density NOT done |
| 3 | Charts tokens | DONE (Ledger canvas is light, mark follows ink). Small bug: Ledger `Indicators`/`Order flow` count badge dark-on-dark |
| 4 | First visit / empty states | PENDING: red "Public copy" toast (line ~4145) over data on every first load, covers Charts help bar; empty screens are one grey sentence |
| 5 | Typography rules | PENDING: Today mixes `h2` UPPERCASE amber with sentence-case panel titles; Brain `p.fig` uppercase; Macro subtitle in caps |
| 6 | Brand lock-up | PENDING: `<title>` "Sokovia Partners · Terminal macro" (not English), no favicon, no loading screen |
| 7 | Unified search | PENDING: `#sd-q` "Search everything" + `#cmd` "Function…" + GO = two boxes |

## Proposals (ranked)

**DES-1 · Quiet first visit (replace the red toast)** — S, risk low
- Change: in the snapshot loader (`S.snapAt=j.at;try{toast('Public copy',…)}`) drop the `toast()` call. Put the time in the
  existing status-bar chip "○ DAILY COPY" → "○ Public copy · data 23 Dec 11:22" with `title=` "Sign in to Claude for the copy
  that updates through the day". Optional one-time inline note under the Today header (`.mu`, dismiss ×, localStorage `pcseen`).
- User notices: no red alert box over the data on landing; the Charts help bar is no longer covered.

**DES-2 · One empty-state component** — M, risk low
- Change: `emptyState(el,{need:'engine'|'data'|'none',title,why,act})` → `<div class="es"><b>title</b><p>why</p><button>`.
  CSS once: `.es{border:1px dashed var(--ln);border-radius:var(--r);padding:24px;color:var(--mu);max-width:560px}`
  `.es b{color:var(--ink);font:600 13px var(--fs)}`. Replace the ~47 variants ("desktop app connected (CONNECT LIVE)",
  "desktop engine (v43)", "arrive with the app connected"…) with ONE wording: "Needs the desktop engine · Connect live".
  No version numbers in user text. Button opens Sources (`#src`).
- User notices: Commodities, FX dashboard, Charts and Brain Fig. 3 stop looking broken for a visitor; one clear next step.
- Flag to `terminal-organizer`: FX › DASHBOARD and Commodities are fully empty for visitors although `snapshot.json` carries
  `mkt`/`cmdty`; check whether they can read the public copy before we style an empty state there.

**DES-3 · One header rule per screen (sentence case + kicker)** — M, risk medium (strings typed in caps)
- Change: `.hd h2{text-transform:none}` with the section as a small kicker: `<h2><small>BRAIN</small> What the market is
  pricing…</h2>` (`small{font:600 11px var(--fs);letter-spacing:.08em;color:var(--mu)}`). `p.fig{text-transform:none}`;
  sub-menu items and tabs sentence case (`#sd-nav .sub a`, `.tabs button`). Uppercase kept ONLY for table heads and kickers.
  Macro subtitle "WHERE IS THE US…" → normal `.mu` text. Lower-case the literal caps strings in the JS that renders them.
- User notices: titles read like a research product, not a 1990s console; same grammar on every screen.

**DES-4 · Amber means "active", nothing else (Bloomberg default)** — S, risk low
- Change: in the bbg block, `.hd h2`, `p.fig`, side-group labels and panel heads → `var(--ink)`/`var(--ink2)`; `#cmd` border
  → `var(--ln)` (amber on focus only); Fig. headers get a 2 px `var(--amb)` left rule instead of amber text + amber rule;
  Charts toolbar `ORDER FLOW` text back to ink (count badge keeps amber). Amber stays for active tab, selection, F-keys.
- User notices: the eye goes to what is selected or alerting; red/green figures stand out more.

**DES-5 · Token sweep with a guard** — L overall (S per batch), risk low
- Change: `tools/hex_audit.js` lists hex literals outside the THEMES/`<style id="terminal">` blocks, grouped by screen; qa_sweep
  fails if the count rises. Batch 1: `color:#fff/#000`, `background:#000/#fff` → `var(--ink)`/`var(--bg)`; `#fb8b1e`→`var(--amb)`;
  `#b32d2f`→`var(--brand)`. Fix the two contrast failures now: Today `⚑` and `#sd-nav span.tw` → `color:var(--mu)`.
  Ledger chart badge: `background:var(--amb);color:var(--bg)`.
- User notices: light themes stop showing black patches; side-menu arrows visible on Ledger.

**DES-6 · Brand lock-up, title, favicon, loader** — S, risk low
- Change: `<title>Sokovia Terminal · Macro</title>`; `<link rel="icon" href="logo-…png">`; header lock-up = mark + "SOKOVIA"
  + one line "Terminal" (the 3-line 9 px "Global Wealth & Infrastructure Partners" moves to the About/Look modal: it is under
  the 11 px minimum). Loading state: mark + "Loading data…" centred in `#main` until the first render.
- User notices: a named product in the browser tab and taskbar; cleaner header.

**DES-7 · One search box (Ctrl+K and /)** — M, risk medium (needs `terminal-organizer`)
- Change: merge `#sd-q` into `#cmd`: one header box, placeholder "Search screens, series or functions (Ctrl+K)", results list
  grouped Screens · Series · Functions; remove the side-menu search row and the GO button (Enter runs).
- User notices: one place to type; +30 px for the menu.

**DES-8 · Density setting** — M, risk low
- Change: `uip.dens` = compact/standard/comfortable → `--rh:18px|24px|28px` on `body`; `td,.row,#sd-nav a{height:var(--rh)}`;
  one select in Look. Default standard (today's rows ≈ 22–24 px).
- User notices: traders get more rows, daytime users more air; same on every screen.

## Also seen (not design-owned)
- English interface rule: Today › Next 72 h shows Spanish event names ("PCE y PIB de EE. UU.", "Tregua de Navidad…") from
  the calendar/news source → data owner should translate or filter.
- Charts: the formula line `yoy(CPILFESL)` wraps under the help bar at 1600 px.
