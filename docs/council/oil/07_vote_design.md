# Oil council · vote · design (24 Dec 2026)

Rule (04_ballot): total = 2×impact + daily use + safety/honesty + effort (5 = small), each 1-5, max 25. Scored from the design view: does it make the chart easier to read at a glance, keep colour for meaning and keep claims honest.

| # | Item | Impact | Use | Safety | Effort | Total | Reasoning |
|---|------|-------:|----:|-------:|-------:|------:|-----------|
| B1 | Expected-range cone + σ chip + calibration line | 5 | 5 | 4 | 3 | **22** | Gives every price a scale ("is this move big?") in one calm shape. HAR is a validated control (F1). Calibration line keeps it honest. Needs care to stay quiet: two thin bands, neutral ink, no fill fight with zones. |
| B2 | Event study bracket on EIA/API/BH/OPEC markers | 4 | 4 | 5 | 3 | **20** | Reuses markers already on the chart; size-only bracket answers "how much can this hour move" without direction. Built on F3 (release days carry the variance). |
| B3 | Session-VWAP deviation bands + z | 3 | 4 | 3 | 4 | **17** | Familiar to traders, cheap to draw, but a third set of bands next to B1 and zones crowds the plot. "Not tested" label is required. Better as a layer in a preset than default. |
| B4 | Historical shock flags on 1D from `D.eventos` | 4 | 2 | 5 | 4 | **19** | Data already exists and is factual; strong context for the daily view. Only useful on 1D, so low daily use. Flags must be small ticks with tooltip, not text in the plot. |
| B5 | CONTEXT · PERCENTILES card (value + percentile line, links home) | 4 | 5 | 5 | 3 | **21** | Turns the loose SPREADS card into one consistent component (row + number line) used elsewhere in the terminal; each row links to its home screen, so no duplication. |
| B6 | EIA surprise vs 5-yr and consensus + archive | 3 | 2 | 4 | 2 | **14** | Useful once a week; consensus has no free source, so the archive starts empty and the card would show an empty state for months. INVENTORIES already holds the 5-yr view. |
| B7 | Volatility seasonality strip under the time axis | 2 | 3 | 5 | 3 | **15** | Honest (volatility, not returns), but another strip under the axis competes with ticks and session shading. Partly covered by B1 widening on event days. |
| B8 | Analogue paths in grey on 1D | 2 | 1 | 2 | 3 | **10** | Grey spaghetti reads as a forecast whatever the label says; thinker advises not to build. Visual noise for little information. |
| B9 | Clean-up: dead code, duplicate equity, repeated chips, second CSV, price ×3 | 4 | 5 | 5 | 4 | **22** | The cheapest way to make the screen calmer: one price, one equity curve, one CSV. Exactly the owner's "más limpio". Should ship before anything is added. |
| B10 | Visual polish: tokens, amber only for playbook/alerts, 11 px chips, short event ticks | 3 | 5 | 5 | 4 | **20** | Design-system rules (colour = meaning, 11 px minimum, tokens not hex) applied to the busiest screen; event ticks free the plot. Low risk. |
| B11 | Layer presets Clean · Trade · Context + "Layers ▾" menu | 4 | 5 | 5 | 3 | **21** | Twelve loose toggles are the main source of clutter; three presets give a sane default and make B1-B4 addable without crowding. Needs `terminal-organizer` sign-off on the control. |

Design recommendation: ship B9 + B10 + B11 first (they make room), then B1, B5, B2, B4 into the Trade / Context presets. Hold B3 and B7 as optional layers; drop B8; park B6 until a consensus source exists.
