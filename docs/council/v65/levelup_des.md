# Level-up · DES · one design system, enforced

**The idea.** Turn the terminal from 63 hand-styled screens into one product built from one kit: a token sheet (colour, type scale, density, radius) and ten components defined once (panel header, KPI tile, table, tabs, button, pill, input, toast, empty / loading / needs-engine state, «How valid» badge). Every screen is rebuilt from that kit, and `tools/qa_sweep.js` becomes a gate that fails the build on a hard-coded hex, text under 11 px, contrast under 4.5:1, a second accent, or a component re-implemented locally.

**Why it lifts the whole app.** A professional judges trust before reading a number. Today the same fact looks different on Today, Macro and Brain (10.5 px text on Cycle, amber on 40 elements, 12 themes with 999 `!important`, three capitalisation styles, empty panels that each explain themselves differently). With one kit: colour means only up / down / alert / selection, so a red cell always means something; the reading speed is the same on every screen; the evidence badge and the empty state look identical everywhere, which makes the honesty layer (EVID, grades, source health) visible instead of buried. Every change is then tested in 3 themes, not 12.

**What it replaces or removes.** 9 of 12 theme blocks (Pau keeps Bloomberg, Ledger and one dark), ~880 `!important`, ~1,100 hex literals, 16 font downloads on first visit, per-screen header and empty-state variants, decorative amber. Adds one setting only: density (compact / standard / comfortable). No new screens.

**Effort.** L, in three passes of M: (1) tokens + type scale + theme cut (B13, B14, B16); (2) components + empty states (B5, B17, B18); (3) gate in `qa_sweep` and density (B15). Charts gets the tokens through `charts-specialist`; layout changes go through `terminal-organizer`.

**How we would know.** `qa_sweep` all screens × 3 themes: 0 hex outside the token block, 0 data text < 11 px, 0 contrast failures, ≤ 1 accent per screen, CSS size down ≥ 30 %, first-visit font requests 0. Before / after screenshots of Today, Macro, Brain, Charts, and Pau reading the morning screen faster.
