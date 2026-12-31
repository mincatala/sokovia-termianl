# Council v65 · ballot (round 2)

Merged where members reached the same item. Full text in the member files.

| ID | Item | From | Effort |
|----|------|------|--------|
| B1 | Official release + FOMC schedule (`sched.json`: BLS, BEA, Census, claims, FOMC 2027) feeding Calendar, Today, TRIANGLE, F3 chip; date-only events lose the fake 14:30 | THK-5, UX-1, ORG-4 part | M |
| B2 | No grade without its benchmark: no silent fallback to the naive grade (use `fcpit.json` consensus grade or mark «vs naive»); Fed row B vs market 2y; «Market vs Sokovia» tile labelled term premium | THK-2, UX-2 | S |
| B3 | Divergence rules carry their evidence: EVID on `rulesEval`, rejected rules out of Today count/Alerts/morning note/SOKO, Sahm line fixed | THK-1 | S |
| B4 | EDGE shows the real research state: rebuild `edge.json` from both gates, staleness chip, HB13/HB46 status, forward tests row | THK-3 | S-M |
| B5 | Source health that persists and reaches empty states: `live/health`, `emptyState` names the failing source, one empty state per view, greyed tabs, finished look; Spanish source names translated | THK-4, ORG-5, DES-6 | M |
| B6 | Today card 1 tells the truth: only prints released in the window count, headline prints first (~25, «Show all»), level series ranked on growth | THK-7, ORG-6 | S |
| B7 | Expected move replaces 1-year σ on Today › Biggest moves (HAR + VIX/MOVE/OVX, wider on event days, frozen and scored, hidden when uncalibrated) | THK-6 | M-L |
| B8 | Recession probability: one home (TRIANGLE › POLICY), NETWORK and Growth read the graded model | ORG-1 | S |
| B9 | Macro models that repeat Bonds or each other: remove 4 cards + duplicate Taylor rule, link «Rate models → Bonds» | ORG-2 | S |
| B10 | Monitor: Swing scanner panel merged into Markets 24/7, whales one line | ORG-3 | S |
| B11 | One event spine: Calendar absorbs Backtest (`#cal/past`), OPEX/VIX expiry in one place, menu 6 → 5 groups | ORG-4 | M |
| B12 | TRIANGLE: consensus first where the model is C (needs Pau's OK) | ORG-7 | S |
| B13 | Three themes (+classic), fonts loaded only when used, print sheet; drops ~999 `!important` | DES-1 | M |
| B14 | 11 px minimum for data, 6-step type scale (Macro › Cycle: 394/534 texts < 11 px) | DES-2 | M |
| B15 | Density setting (deferred since v47) | DES-3 | S-M |
| B16 | Colour budget: amber = active only, red = down/alert | DES-4 | S |
| B17 | One capitalisation rule; Ledger «Fig. 1: 1 ·» bug | DES-5 | S-M |
| B18 | One date format; language tag in Monitor | DES-7 | S |
| B19 | Today labels say what they do («→ Network»), first-visit window, drop «last session» | UX-3 | S |
| B20 | Command words a trader types (THEME, LOOK, STABLECOINS, ETF FLOWS, CONSENSUS, OPEC, ISM, JOBS REPORT, MORNING…) | UX-4 | S |
| B21 | Ended Polymarket markets: ENDED chip, sorted last, open on first live market | UX-5 | S |
| B22 | SOKO says it needs the engine before the click; chip translated | UX-6 | S |
| B23 | Skip to content + focus on route change | UX-7 | S |

Score each item: score = 2×Impact + Frequency + Safety + Effort fit (each 0-3, max 15). Veto only if it breaks an owner rule or the item is wrong.
