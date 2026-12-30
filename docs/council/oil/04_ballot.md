# Oil council · ballot (merged from 01_thinker, 02_organizer, 03_design)

Score each item 1-5 on: impact (×2), daily use, safety/honesty, effort (5 = small). Total = 2×impact + use + safety + effort (max 25). Same rule as docs/council (v47).

| # | Item | From |
|---|------|------|
| B1 | Expected-range cone / bands right of the last bar: ±1σ/±2σ from HAR realised vol (HL 1h + daily), wider on event days (F3), anchored to prior settle; legend chip "−1.4σ · range 82 % of expected"; calibration line (68 % band hit-rate over 250 d, "uncalibrated" outside 60-76 %) | thinker 1, organizer 1, design D2 |
| B2 | Event study on the existing EIA/API/BH/OPEC markers: typical absolute move in the next 1-2 h (median, p80) vs a normal hour, drawn as a bracket on the next event and in the tooltip; size only, never direction | thinker 2, organizer 2, design D1 |
| B3 | Session-VWAP deviation bands ±1σ/±2σ + z with its percentile in the legend ("mean reversion not tested") | thinker 3, design D4 |
| B4 | Historical shocks as flags on the 1D chart from the existing Backtest seed `D.eventos` (35 events since 1990, reactions +1/+5/+20/+60 d), linking to #bt | organizer 3, thinker 7 |
| B5 | SPREADS & POSITIONING → CONTEXT · PERCENTILES: rows with value + percentile number line: day move in σ, realised vol, Brent−WTI, M1−M2 / roll yield, Cushing vs 5-yr, CFTC managed money; each "›" to its home screen | organizer 4, design D3, thinker 5 |
| B6 | EIA inventory surprise vs 5-yr same week and vs consensus, start a weekly consensus archive | thinker 4, organizer 2 |
| B7 | Volatility seasonality strip under the time axis (which hours / weekdays oil moves; volatility not returns) | thinker 6, design D5, organizer 6 |
| B8 | Analogue paths in grey on 1D, off by default | design D6 (thinker: do not build) |
| B9 | Clean-up of the oil screen: dead code flowH/lines, duplicate equity curve #cm-oileq, stepsD chips repeating status dots, second CSV button, price shown three times | organizer 5 |
| B10 | Visual polish: colour tokens (amber only for playbook/alerts), min 11 px text on chips, future-event lines as short ticks (full line on hover) | design polish |
| B11 | Layer presets Clean · Trade · Context + "Layers ▾" menu instead of 12 loose toggles | design polish |
