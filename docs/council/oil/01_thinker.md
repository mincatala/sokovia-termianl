# Oil council · 01 · Quant thinker (24 Dec 2026)

Not investment advice. No data was queried for this note. Numbers marked (guess) are priors, not measurements.

## Starting point
- **First principles.** A context panel does not take money from anyone. It is worth something if it stops the trader losing to the people who do: market makers and HFT, which take the first seconds after EIA, and risk-premium holders. So the useful context is about **size and timing** (how far, when). Direction is not.
- **Base rates.** The chance that one retail researcher finds a directional intraday WTI edge in public context: about 3 % (guess). H41, H5 and H6 failed, and so did 23 other hypotheses. What does hold across our record is about size: vol clustering (F1) and event-day variance (F3 is 2-3x for the 2y). The chance that a vol-based range band is calibrated to within ±5 pp: about 70 % (guess).
- **Inversion: how to guarantee failure.** Show average returns after events, monthly seasonality, or overbought arrows. Calibrate on a sample that includes today. Mix HL 24/7 perp hours with CME hours without saying so. Every proposal below avoids all of these.

## Proposals (ranked)

### 1. Expected range bands (day and week)
- **User sees:** thin ±1σ and ±2σ lines from the day's open (on 1H and 5m) and from the week's open (on 1D). There is one tag, «68 % band hit 71 % of the last 250 days».
- **Where:** in the chart as axis tags only, under a new toggle `rg`.
- **Data:** HL candles exist today. CL=F daily comes from `mkt`/`xhist`. ^OVX via yfinance would be a new state field (S).
- **Method:** σ comes from a HAR on daily realised vol (1/5/22 days), blended with OVX/√252 when OVX is present. The bands are estimated with data up to yesterday only, and the multiplier on event days comes from #2.
- **Label:** descriptive. Calibration is shown.
- **Effort:** S-M.
- **Red team:** the weekend and holiday hours on HL are thin, so the bands are anchored to the CME day open.
- **Kill:** if coverage over 250 days falls outside 60-76 %, the hit-rate tag turns red and the band is relabelled «uncalibrated».

### 2. Event-window volatility profile
- **User sees:** each API, EIA, Baker Hughes and OPEC marker gets a chip such as «EIA: median |move| 60 min 0.9 %, 2.1× a normal hour, n=98». The next event shows in `oilNext` along with its expected range.
- **Where:** existing `oilEvents` markers and their tooltip.
- **Data:** yfinance CL=F 1h (about 730 days, so roughly 100 EIA events) plus HL 1h. The pipeline computes the profile weekly.
- **Method:** compare |return| and the high-low range in the window [t, t+60 min] with the same clock hour on days without the event. Times are ET and DST-aware, and holidays shift as in `oHol`.
- **Label:** descriptive. **Size only. Average direction is never shown** (with n≈100 the mean has t≈0 and only invites bias).
- **Effort:** S.
- **Kill:** if the event's ratio is below 1.3× or n < 40, the chip is dropped for that event type.

### 3. Deviation gauge (σ from session VWAP)
- **User sees:** a single number in the legend, such as «+1.8σ vs NY VWAP · 92nd pct (60 d)», plus faint ±1/2σ VWAP bands.
- **Where:** legend `#ol-leg` and SESSION LEVELS (`oilSess` already has the session cut).
- **Data:** HL candles with volume, which exist today.
- **Method:** deviation = (price − session VWAP) / intraday σ from #1, and its percentile is taken against the same session over 60 days.
- **Label:** descriptive. The line reads «mean reversion not tested; H30/H31 residual reversal was eaten by costs».
- **Effort:** S.
- **Red team:** this is the proposal most likely to be read as a signal. No arrows and no colours for overbought or oversold.

### 4. Inventory surprise line
- **User sees:** after each EIA release, one line in the diary and on the marker: «Crude −4.1 M vs 5-yr same week −0.6 M (z −1.4); consensus −1.8 M».
- **Where:** EIA marker tooltip and the PLAYBOOK context line.
- **Data:** `S.cmdty` EIA vs 5-yr exists. The FF consensus covers the current week only, so an archive starts now (engine, S).
- **Method:** z of the change against the same week across 5 years. A scatter of surprise vs 30-minute reaction stays hidden until there are 52 archived weeks.
- **Label:** context. The price impact is captured within seconds («true, not tradable»).
- **Effort:** S.

### 5. Curve and positioning strip
- **User sees:** one row in SPREADS & POSITIONING: «M1−M2 +0.42 (81st pct) · backwardation · MM net long 34th pct».
- **Where:** the existing card. No new block.
- **Data:** `S.cmdty` curves and CFTC data exist.
- **Method:** percentiles over the engine's own history and over 5 years for COT.
- **Label:** context, regime only. The text says carry (H5) and contrarian positioning (H6) were rejected as signals.
- **Effort:** S.

### 6. When oil moves: hour × weekday vol heat
- **User sees:** a slim strip under the time axis (1H/5m) shaded by typical |return| for that hour. The NY open, the 14:30 ET settlement and EIA Wednesday stand out.
- **Where:** a time-axis band in the chart. No panel.
- **Data:** HL 1h plus CL=F 1h.
- **Method:** median |return| by hour and weekday over 2 years, scaled by the day's σ.
- **Label:** descriptive. Vol and volume only, **not returns**.
- **Effort:** S.

### 7. Curated oil event log (history the user asked for)
- **User sees:** on 1D, small flags for OPEC+ decisions, SPR releases, sanctions and hurricanes, each with one line on «what happened». No statistics.
- **Where:** `oilEvents` on 1D only, as a merged chip when flags crowd.
- **Data:** a manual JSON for 2020 onward plus `S.ecal` going forward.
- **Label:** context.
- **Effort:** S.
- **Red team:** narrative fallacy. It explains the past and predicts nothing, so the log does not include analogue returns.

## Do not build
- **Directional event studies** («WTI rises after EIA draws on average»): the samples are small, it has been arbitraged in seconds, and it invites trading against HFT.
- **Monthly or weekday return seasonality:** about 20 independent years per month bucket, which is pure overfitting. Showing it legitimises it.
- **Pattern analogues** («the 5 most similar past charts led to +3 %»): this is selection on hidden degrees of freedom and leaks look-ahead through normalisation. It is the narrative fallacy with decimals.
- **OVX − realised vol as a trade signal:** H27 and H37 showed the premium is real but the timing fails.
- **Probability of touching a level** without published calibration: it looks precise and isn't.
- **Any new composite «oil score»:** H41 already failed, and a second score would spend DSR budget for a label.

**Pre-mortem (12 months on, failed):** (1) the bands were read as targets and traded as mean reversion; (2) the event profiles were built on HL hours and broke on CME holidays; (3) the screen got crowded and Pau turned it all off. Mitigation: axis tags only, one toggle each, and calibration printed next to every number.
