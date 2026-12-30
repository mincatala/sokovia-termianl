# Oil council · 03 design and visualisation (24 Dec 2026)

Author: `design-director`. How historical and quantitative context should look on the oil chart and cards. No new screens.

## Benchmark (patterns only, checked 24 Dec 2026)
| Pattern | Seen in | What to take |
|---|---|---|
| Event marker + typical-move bracket | TradingView community "expected-move map" / earnings-move scripts | The past distribution of the move sits *at the event*, as a bracket, not a table |
| Expected-range cone | Options platforms (implied move), vol desks | Range ahead of the last bar, symmetric, says "size, not direction" |
| Deviation bands with one read-out | Bloomberg/TradingView band studies | Thin lines, no fill; one number (z) in the legend |
| Seasonality strip | Seasonax, TradingView seasonals | A thin tinted strip under the axis, not a second chart |
| Analogue ghosts | Research houses ("similar years") | Faint grey paths + one median line, honest n |

Rule for all: **context is grey, meaning is colour.** Context layers draw in `--ink`/`--mu` at low alpha; only the price, up/down and the playbook keep colour. Labels go through the existing `tags` collision system at the right edge, never floating in the pane.

## Proposals (ranked)

### D1 · Typical-move bracket on the next event · S-M · descriptive
- **Sees:** the next EIA/API/Baker Hughes/OPEC marker gets a thin vertical bracket at its time: inner tick = median |move| in the following hour, outer = 80th percentile, centred on the last price. Past markers beyond p80 get a small ring; the rest stay silent.
- **Where:** existing `ov.ev` layer; tooltip text "Last 52 EIA reports: median 0.9 %, p80 1.6 % (descriptive)".
- **Data:** HL 1h candles (exists, ~7 months) for a quick version; pipeline adds yfinance CL=F hourly (730 d) for n ≥ 100. Event times already in `oilEvents`.
- **Method:** event study of |return| t→t+1h (and t+1d for 1D) per event type; percentile from the sample.

### D2 · Expected-range cone right of the last bar · S · context (vol forecast)
- **Sees:** a soft symmetric fan from the last price into the empty future slots: ±1σ line, ±2σ dashed, no fill beyond 6 % alpha; edge values only as two right-axis tags. Widens visibly across a scheduled EIA day.
- **Where:** default-on for 1H and 1D, part of the price pane; no new toggle (folds into "Sessions/levels" context).
- **Data:** exists (candles); optional ^OVX from yfinance in the pipeline.
- **Method:** HAR realised vol (research F1: vol forecasts hold) scaled by √horizon, event-day multiplier from F3 (CPI/EIA-type days ≈ 2-3x variance). Label: "range, not direction".

### D3 · "Where price stands" card · M · descriptive
- **Sees:** the SPREADS & POSITIONING card becomes CONTEXT · PERCENTILES: 6 rows, one visual each (a number line with a dot, same component as TRIANGLE): today's move in σ, 20d realised vol pctl (5 y), Brent−WTI pctl (exists), roll yield pctl (`S.cmdty`), Cushing vs 5-year (`S.cmdty` EIA), managed-money net pctl (CFTC). Dot turns colour only beyond p10/p90.
- **Where:** replaces the current card, same slot. Missing rows say why inline.
- **Data:** exists in `S.cmdty`, `S.oil.st.spreads`, `mkt`/`xhist`.

### D4 · Deviation band (z vs session VWAP) · S · descriptive
- **Sees:** two thin ±2σ lines around an anchored session VWAP, no fill; legend reads `z +1.8`. Only outside ±2σ the line segment takes `--up`/`--dn`.
- **Where:** replaces the EMA20 toggle visually when the variant view is off (proposal to `terminal-organizer`: one "Mean & bands" toggle that holds EMA20 and VWAP±σ, toolbar −1).
- **Data:** exists (candles + volume).

### D5 · Seasonality strip · S · descriptive
- **Sees:** a 6 px strip under the time axis on 1D: average WTI return of that calendar week over 15 years, tinted up/down by sign with alpha by t-stat; on 1H the same strip shows typical volatility by hour of week.
- **Data:** `xhist` CL=F long history (exists, daily); hourly from HL/yfinance.

### D6 · Analogue ghosts (1D only, off by default) · M · descriptive, last
- **Sees:** 5 faint grey paths of the most similar past 20-day windows continuing into the future slots, one median line, label "5 analogues since 2000 · descriptive, not a forecast".
- **Risk:** reads as prediction; keep off by default, never in PNG export unless on.

## Polish fixes in the current code
1. **Hard-coded colours → tokens.** `oilChartDraw` uses `#f5a524` for events, POC, playbook and in-zone (four meanings, one colour), plus `#a78bfa` (EMA), `#6ea8fe` (dollar), `#e6c069` (OI), `#f5d33b` (liq tags); `cmOil` uses `#16c784/#ea3943/#8a94a6` in `ST` and `dot` instead of `--up/--dn/--mu`. Proposal: `--amb` reserved for playbook/alerts; events become `--ink2` chips; add series tokens `--s1…--s4` for EMA, dollar, OI, other crude; liq tags keep yellow as the heatmap legend.
2. **Text below the minimum.** Event chips at 9 px and the playbook label at 9.5 px, uppercase on black, break the 11 px data rule; set 11 px tabular and sentence case ("EIA", "Playbook · demand 71.20–71.45 · held 64 %"). Future event lines run full height dashed through the candles: draw a 6 px tick at top and bottom and the full line only on hover.
3. **Crowded toolbar.** 2 coins + 3 timeframes + 12 overlay toggles in one row. Proposal for `terminal-organizer`: three presets (Clean · Trade · Context) plus a "Layers ▾" menu with the 12 switches grouped Price · Flow · Context; the toolbar keeps coin, timeframe, preset.

## Sources
[TradingView · Event expected-move map](https://www.tradingview.com/script/wqJLLNwK-CA-Event-Expected-Move-Map-v1/) · [TradingView · Earnings move volatility radar](https://www.tradingview.com/script/G8q72E0C-Earnings-Move-Volatility-Radar/) · [TradingView · seasonality scripts](https://www.tradingview.com/scripts/seasonality/) · [Seasonax FAQ](https://www.seasonax.com/faq/)
