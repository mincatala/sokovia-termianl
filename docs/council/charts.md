# Charts: council round 1 (charts-specialist)

Base: `node tools/charts_smoke.js` gives PASS (base 2.4 ms, overlay 0.8 ms, no console errors). I also ran my own Playwright checks at 100 % and 125 % (dpr 1.25) on BTC 1h/15m synthetic, a kPEPE-like price (0.0000109), drawings, measure, Delete, Ctrl+Z and right-click.
The first three are bugs and the last three are gaps against TradingView. Everything is on the Hyperliquid path only.

## CH-1 · BUG · Candle history shrinks to 300 bars and goes stale with hidden gaps
- Seen: `gcMtf` (the ALL TF strip, on by default) sends `hlc n:300` every 90 s using the **same key** `GC|coin|iv` as the main chart, and `onHlc` replaces the cache. I simulated a 1500-bar 4h cache, and one `onHlc` call left 300 bars. So switching to 4H/1D shows about 50 days instead of 250.
- Seen: `gcLoad` never refetches a key that already exists. `hlsub` follows only one coin|iv at a time, so a symbol you come back to keeps its old candles and the newest ones are appended right after them. On a bar-index axis that gap is **invisible**: 10:00 sits next to 14:00. `onHlk` also pushes a candle after missed intervals (WS reconnect, sleep) without backfilling.
- Change: `onHlc` merges by `t` (Map: the newer value wins, never ends up shorter, sorted). `gcLoad` refetches (merge) when `S.hlc[k].at` is older than max(60 s, 1 iv) or when `GV.sub` switches to this key. `onHlk`: if `m.k[0] > L[0] + iv`, schedule one merge refetch. `gcMtf` keeps n:300 but goes through the merge. Add a smoke check: 1500 + onHlc(300) = 1500.
- User sees: 4H/1D keep their full history, and the last candles are always continuous after switching symbol or waking the PC.
- Effort S · Risk low (page only; the `GV.nb` advance rule still holds because n only grows).

## CH-2 · BUG · Right-click menu misplaced at Look › Size, and the hover bar covers the legend
- Seen at 125 %: right-click at client (818,536) opens the menu at (1022,670), about 200 px off (screenshot). `CTXM` sets `left/top` from `e.clientX/Y` without `/GZ()`. `PNGBAR.place` has the same problem.
- Seen: `#ctb` (EXPAND · COMPARE · 🎨 · PNG) is pinned top right of `#gc-cv` and sits **over the OHLC legend** at 125 % or with a wide panel. EXPAND repeats FULL. Its titles are in Spanish ("Colores", "Descargar imagen").
- Change: divide by `GZ()` in the `CTXM` contextmenu handler and in `PNGBAR.place`. In the mouseover handler, skip `#ctb` for `canvas#gc-cv`, and move Compare and Colours into the canvas right-click menu (see CH-5). Make the titles English.
- User sees: the menu opens under the cursor at any size, and nothing covers the O/H/L/C.
- Effort S · Risk low.

## CH-3 · BUG · Low-price markets (kPEPE, kBONK, small HIP-3 names): clipped tags, uneven ticks
- Seen at 0.0000109: the EMA tags are cut ("0.0000109" with the end missing) by the fixed 74 px axis. A 2.5e-8 step is printed with 8 decimals, so the labels read 1117/1115/1112/1110, which look uneven. The legend change reads "-0.00000003291 (-0.30%)" and runs into the hover bar.
- Change: in `gcPriceTicks`, take the decimals from the step (a 2.5 step gets one more digit). In `gcDraw`, set `RA = max(74, widest tick/tag label + 10)` and keep it in `GV.q.RA` so `gcCross` and the tags use it. In `gcLegend` / `#gc-ohlc`, show the change with the price's decimals (Hyperliquid prices have at most 5 significant figures).
- User sees: an even ladder and full tags, like TradingView's auto-width axis.
- Effort S · Risk low-medium (the axis width feeds PW, so rerun the smoke and `qa_sweep` on studio).

## CH-4 · GAP · Editable drawings (select, move, delete, undo)
- Seen: dragging the handle of a trend line pans the chart, and Delete and Ctrl+Z do nothing. The only way to edit is ⌫ Eraser. 🗑 deletes every drawing on the market in one click, with no confirm and no undo. A horizontal line or alert has no tag on the price axis, only a label at PW-150 in the middle of the plot.
- Change: hover hit test with `drDist` (highlight, pointer cursor). In `pointerdown`, before the pan: if a drawing is hit, select it (GV.sel). Drag an end (t,p through `GV.map.tOfX` plus `gcSnap`) or the whole drawing, repainting only `gcCross` while dragging and calling `gcDraw` on release. Delete/Backspace removes the selection. Ctrl+Z / Ctrl+Shift+Z work on a 50-step stack of `GDRAW[coin]` snapshots. 🗑 shows an "Undo" toast. Alt+H/T/R/F/A select the tools and Alt+Shift+R resets the view (TradingView keys, which avoid the bare-key handler). Price-axis tags for `h` and alerts go through `gcAxisTags` spans, so the tick labels give way.
- User sees: drawings behave like TradingView, and a misclick can be undone.
- Effort L · Risk medium (pointer routing: tool, then drawing, then pan; check the eraser and magnet still work).

## CH-5 · GAP · A right-click menu made for the chart, and a full snapshot
- Seen: the canvas menu has only Copy/Save image, and the PNG is the **base layer only**: no last-price tag or countdown, no legend (that is DOM `#gc-leg`), and the file is named "chart".
- Change: in `CTXM.items`, when the target is `#gc-cv`, use the price under the cursor (`GV.map.Yinv`) to offer Reset chart view, Add alert at {fmtP(p)}, Horizontal line at {p}, Copy price, Compare… (moved from `#ctb`), Remove drawings (with undo), then Copy / Save image. For the image, draw a new canvas with base + `#gc-ov` + a header line (symbol · iv · Hyperliquid · O H L C · UTC time) and a footer "Sokovia Partners · Not investment advice". Name it `SYM_iv_YYYYMMDD-HHMM.png`.
- User sees: TradingView's chart right-click, and snapshots ready to share in a report.
- Effort M · Risk low.

## CH-6 · GAP · More history when you scroll left (still Hyperliquid)
- Seen: the history is fixed at 1500 candles (1m is about 25 h, 15m about 15 days). Hyperliquid's `candleSnapshot` serves the last 5000 candles of each interval.
- Change: `collector.mjs` `hlCandles` accepts `c.end` (the startTime/endTime window ends there), then run `python tools/stamp.py`. In `gcDraw`, when the left edge comes within 30 bars of index 0, send once `hlc {end: first t - 1, n: 1500}`. In `onHlc`, prepend (merge from CH-1) and move `GV.right += added` so the view does not jump. Draw a thin "loading…" at the left edge, and "start of Hyperliquid history" when nothing comes back.
- User sees: TradingView-style endless scroll-back up to 5000 bars.
- Effort M · Risk medium (needs the engine restart and `stamp.py`; not verifiable here without live Hyperliquid).

Order: CH-1, CH-2, CH-3 (bugs, one PR) → CH-4 → CH-5 → CH-6.
Not verifiable without the engine: live hlk/hlsub reconnection, the real Hyperliquid limit of 5000 candles per interval, and whether HIP-3 alerts fire (`alertCheck` gets HIP-3 prices only from the hlk of the open chart, so an alert on xyz:GOLD only fires while GOLD is on screen).
