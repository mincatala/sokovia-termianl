# Council v57 · synthesis (25 Dec 2026)

Four members reviewed the whole terminal independently (01 thinker, 02 organizer, 03 design, 04 UX). Their 12 big ideas collapse into 6, ranked by how many members reached them on their own (convergence) and by impact on Pau's daily use.

## What the review found
- 28 of 65 routes open empty for a visitor: the repo snapshot holds 12 of 21 `live/*` docs (no mkt, surp, gex, nowc, fchist, chain, cmdty, oil, xhist). Charts is black without the engine.
- The terminal contradicts its research: H21 found the liquidation imbalance has the reversed sign, yet Charts LIQ HEATMAP and the oil playbook use liquidation pools as targets; `oilZones` held rates and `gcOF` patterns are in-sample.
- Duplicates: six «summary» screens, four calendars, three event studies; validated F3 (CPI/payroll days ≈ 2-3x 2y variance) shows nowhere.
- Visual system: 12 themes, 16 font families loaded, 1,043 `!important`, 18 font sizes, 12 h clocks against the 24 h rule, two Δ colour rules side by side.
- Technically clean: 0 console errors, routes < 45 ms.

## Big ideas, ranked
| # | Idea | Members | Effort |
|---|------|---------|--------|
| 1 | Evidence layer: every reading badged Tested / Descriptive / Refuted (H-id) / Untested with source and time; one RECORD screen with every frozen claim (TRIANGLE, ranges, oil books, signals, Pau's own scenarios) | 4/4 | M |
| 2 | Expected-move engine + event-day cockpit: one HAR + implied vol + calendar + GEX range per ~12 assets, scored daily; one event model (consensus, Sokovia, typical move, Polymarket, portfolio exposure) feeding Calendar and a T−60/T+60 cockpit on Today | 3/4 | L |
| 3 | Always-full terminal: `live/health` per source, full public copy (warn on missing docs, browser-side sources where CORS allows, Charts falls back to daily closes), one session with the engine certifies the «not yet seen with real data» modules | 2/4 | M |
| 4 | Built around the routine: Today as a 5-step routine, menu in 5 groups, one Ctrl+K palette, three saved desks (Morning, Macro, Trading) | 2/4 | M |
| 5 | One inspector for any number + watchlist and alerts on any series | 2/4 | M-L |
| 6 | One Sokovia look: 2 themes + classic, token sheet, 6-step type scale, density setting; Sokovia Brief as a one-page PDF | 1/4 | L |

## Polish (safe, any release)
24 h clocks and one date formatter (Madrid) · H21 note or no liquidation targets · «in-sample» next to held rates · MACRO 9 → 7 and delete orphan views/Lab UI · Companies dead click · command synonyms (fomc, copper, polymarket, credit spreads; wti → Commodities) and a neutral 3 s toast · «Surpr.» → «vs trend σ» · one Δ colour rule with legend · neutral GO button · load only the selected font · Brain opens on a node with data · Calendar ↔ TRIANGLE links · FOMC dates in the calendar.
