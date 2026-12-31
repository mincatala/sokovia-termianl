# Oil council · vote of the thinker

Rule (04_ballot): total = 2×impact + use + safety + effort (each 1-5, effort 5 = small; max 25).
How I scored: does it describe risk honestly without implying a direction nobody has tested? Twenty-three rejections through the gate tell us that signals with a direction do not hold up. Size and context (volatility, event moves, percentiles) do hold up (F1 and F3 are valid), so items like that score higher on safety and impact.

| # | Item | Impact | Use | Safety | Effort | Total | Reasoning |
|---|------|-------:|----:|-------:|-------:|------:|-----------|
| B1 | Expected-range cone (HAR ±1σ/±2σ, wider on event days, calibration line) | 4 | 5 | 4 | 2 | **19** | Built on what was validated (F1 HAR, F3 event-day variance), and the calibration line keeps it honest. It needs an intraday HAR fit and a hit-rate record, so the effort is real. |
| B2 | Event study on EIA/API/BH/OPEC markers (size only) | 4 | 4 | 5 | 3 | **20** | Same class as F3 (scheduled releases move variance). Size only, never direction, so it cannot be read as a signal. It reuses markers that already exist. |
| B3 | Session-VWAP deviation bands + z | 2 | 4 | 3 | 4 | **15** | Cheap and seen every day, but the bands invite mean-reversion trades nobody has tested (H30/H31 reversal died on costs). The "not tested" label only partly fixes that. |
| B4 | Historical shocks as flags on 1D from `D.eventos` | 3 | 2 | 4 | 4 | **16** | Good context that reuses an existing seed and links to #bt. But on a 180-day 1D view almost none of the 35 events since 1990 will appear, so it adds little day to day. |
| B5 | CONTEXT · PERCENTILES card | 4 | 4 | 4 | 3 | **19** | Answers "is today unusual?" in one place with links to the home screens, with no claim about direction. Some inputs (Cushing, CFTC) come from other docs, hence effort 3. |
| B6 | EIA surprise vs 5-yr and vs consensus + consensus archive | 3 | 2 | 4 | 2 | **14** | Fair as a number, but it is weekly and no free consensus source exists. The archive only pays off after months, and the 5-yr comparison already lives in INVENTORIES. |
| B7 | Volatility seasonality strip (hours / weekdays) | 2 | 3 | 5 | 4 | **16** | Honest (volatility, not returns) and cheap, but it mostly repeats what B1/B2 already capture and adds another band under the axis. |
| B8 | Analogue paths in grey on 1D | 1 | 1 | 1 | 3 | **7** | Narrative fallacy in picture form: "past paths like today" look like a forecast and have no out-of-sample test behind them. Do not build. |
| B9 | Clean-up (dead code, duplicate equity, repeated chips, second CSV, price ×3) | 3 | 5 | 5 | 5 | **21** | Pau's own rule (remove what repeats). Every visit benefits, risk is zero, effort small. Impact 3 only because it adds no information. |
| B10 | Visual polish (amber tokens, ≥ 11 px chips, short event ticks) | 2 | 5 | 5 | 4 | **18** | Readability seen every day at low risk. Small gain. |
| B11 | Layer presets Clean · Trade · Context + "Layers ▾" | 3 | 5 | 5 | 3 | **19** | Twelve loose toggles is the main cause of the clutter Pau complains about. Presets fix it without removing anything. Effort is medium because of localStorage migration and checking every toggle. |

Ranking: B9 21 · B2 20 · B1 19 · B5 19 · B11 19 · B10 18 · B4 16 · B7 16 · B3 15 · B6 14 · B8 7.

Not investment advice.
