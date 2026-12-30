# Council v65 · brief (30 Dec 2026)

Pau: «reúne a la junta y mira ya qué mejorar». The live artifact is v64 (this branch, `index.html` = live). Read CLAUDE.md first (state v37-v64), then `docs/STRUCTURE.md`, `docs/DESIGN.md`, `docs/council/v57/` (last whole-terminal council) and its synthesis.

OUT OF SCOPE (other threads work on them now): Charts (`#studio`, candles, liquidation heatmap), the daily snapshot automation, and the stock scanner / swing options module (`#scan`). Do not propose anything there.

IN SCOPE: everything else — Today, Macro, Bonds, FX, Commodities (incl. oil tab), Machines, Brain (all tabs), EDGE, Calendar, Monitor, Look/themes, navigation, SOKO, empty states, engine/data robustness as the user sees it.

Owner rules (keep): no investment advice («Not investment advice», scenarios with levels only); no new screens for the sake of it; remove duplicates where irrelevant; only research-validated signals go into Brain; never keys in code; interface in English.

Method: actually look. Serve the repo (`python3 -m http.server 8765` in the repo root, in the background; pick another port if taken) and use Playwright (`require('playwright')`, chromium.launch(), viewport 1600x900) to open the screens; `tools/qa_sweep.js` exists. The engine is off in the container, so the page runs on `snapshot.json` (public copy) — judge empty states with that in mind. Also read the code you criticise. Since v57, check which deferred items are still open (v57 ideas 2-6, «Not done» items) and whether they still matter.

DO NOT edit index.html, collector.mjs or any existing file. Write only your own file `docs/council/v65/<your-id>.md`:
- 3-line summary of what you found (with numbers where you have them).
- Up to 7 proposals, each: ID (e.g. ORG-1), title, what exactly changes (screen, function names), why it helps Pau's daily use (evidence you saw), effort S/M/L, risk, and what it removes if anything.
Keep it under 900 words. Your final message: the list of IDs and titles, one line each.
