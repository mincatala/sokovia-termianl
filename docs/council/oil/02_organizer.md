# Oil council · 02 · organizer (terminal-organizer)

Checked against `index.html`, `collector.mjs` and `data.json` on 24 Dec 2026. Rule: oil data that already has a home elsewhere feeds the oil chart as a number, a row or a marker with a link. It is not drawn a second time. No new screen, view, F-key or side entry.

## Ranked proposals

**1. Expected-range band and deviation chip (the "how far is this move" answer)**
- *User sees:* on 1H/5m, two faint lines at ±1σ and ±2σ of the expected daily move, both anchored at the prior settle (18:00 ET). A header chip shows "today −2.1 % = −1.4σ · range 82 % of 20d ATR". On 1D the chip shows the z-score vs the 50-day mean and the percentile of the 20-day return since 1999.
- *Where:* the chart (new toggle `ov.xr` next to Sessions). The chip goes into the existing SVG header chips (BIAS/RADAR…).
- *Data:* today's σ is 20-day realised vol from the HL 1h candles. The pipeline adds `^OVX` (CBOE crude implied vol, via yfinance), and the band uses it when present. If OVX exists, add one line: "implied 38 % vs realised 31 %". Percentile from `xhist.mr['CL=F']` (monthly since 1999, exists). OVX is new (one cheap state field).
- *Label:* descriptive. *Effort:* S.

**2. Oil-week event study on the existing markers**
- *User sees:* hovering or clicking an EIA/API/BH/OPEC marker shows "EIA · median |move| next 2 h 0.9 % vs 0.35 % for a normal Wed hour · n 104". For EIA it also shows the print: actual vs the usual change for that week (5Y) and vs consensus, in σ.
- *Where:* the tooltip of the `oilEvents` markers, plus the `oilNext` header line ("Next: EIA in 19h · usually 2.6× a normal hour").
- *Data:* the 2-hour moves come from 1h CL=F, about 2 years from yfinance in the pipeline (new small field `evstat`, computed weekly). The "usual Δ this week" is already in `cmInv`/`cmSeas` (`S.cmdty.inv`), so we reuse it and don't recompute. Consensus/actual come from `S.ecal` ("Crude Oil Inventories").
- *Label:* descriptive (in-sample event study, no direction claimed). *Effort:* M.

**3. Historical shocks on the chart, from the existing Backtest seed**
- *User sees:* on 1D, a small flag at each shock in the window (2026: Iran strikes 27 Feb, UAE leaves OPEC 30 Apr, Yemen Sep, tanker attacks 16 Dec). Hovering a flag shows "WTI +1d/+5d/+20d after this event; median of its category (Gulf shock) +1.8 % / +3.9 % · n 14 · Backtest ›".
- *Where:* the chart's event layer (`ov.ev`, which then holds both weekly releases and shocks). Full table stays in `#bt` (F8), the home of event studies.
- *Data:* `D.eventos.lista` and `D.eventos.stats`, which exist (35 events since 1990, Brent/WTI at 4 horizons).
- *Label:* context. It is seeded data; say so and give the date of the last event.
- *Effort:* S. The seed must be kept current by hand.

**4. One FUNDAMENTALS block instead of sending the trader to three tabs**
- *User sees:* the SPREADS & POSITIONING card becomes SPREADS, CURVE & STOCKS with three more rows, each with a value, a percentile and a "›" link:
  - WTI 1–12M spread and annualised roll yield, with its percentile (`cmdty/curve`);
  - US crude and Cushing vs the 5Y average for the week (`cmdty/inv`);
  - managed-money net % of OI, with its 3Y percentile and weekly change (`cmdty/pos`).
- *Where:* the existing card in the right column, no charts.
- *Data:* `S.cmdty.crv` / `inv` / `cot`, all of which exist with the engine on. If one is missing (for example, no EIA key), its row says "—" and links to Sources.
- *Label:* descriptive. *Effort:* S.
- *Remove:* the Cushing EIA line under the satellite shadow sparkline, if any remains, because this row is its home on this screen.

**5. Remove what is shown twice or never shown (clean-up, no feature)**
- `flowH` (6 step boxes + validation bar) is built in `cmOil` but never rendered: delete it.
- `lines` (the source list) is never rendered either: delete it. The health dots in `olbar` already cover sources.
- `stepsD` chips in the account card repeat the status bar's health dots and the validation line: remove them.
- Account equity is drawn twice: `#ol-eqc` in the card and `#cm-oileq` in `<details>`. Keep `#ol-eqc` (both books, with max DD) and drop `cm-oileq`.
- The trades CSV button appears twice (journal box and `<details>`). Keep it in `<details>` only.
- The live price appears three times (toolbar `#ol-pxh`, chart last-price tag, WTI/Brent mini cards). Drop it from the mini cards; their job is probability and pushes.
- *User notices:* a shorter right column, nothing missing. *Effort:* S.

**6. Seasonality, as one line, not a table**
- *User sees:* one line in the PLAYBOOK footer: "December since 1999: WTI up 44 % of years, median −1.1 % · seasonal, no edge claimed".
- *Data:* `xhist.mr['CL=F']`, which exists.
- *Home:* the seasonality table stays in `fx/seas`. Add WTI as one more row there (it already holds gold), not a new table here.
- *Label:* descriptive. *Effort:* S.
- *Rank:* low: monthly crude seasonality is weak; it costs one line.

## Not proposed
No second inventories/curve chart here, nothing in Brain (H41 rejected, nothing above passed the gate), no sub-tabs (rule (i')).

## Navigation
No change to `SIDE`, F-keys, `SECT` or `CMDS0`; new toggle `xr` in `OLT.ov`. `nav_check.js` and `qa_sweep.js` on `cmdty/oil`, `bt`, `fx/seas`.
