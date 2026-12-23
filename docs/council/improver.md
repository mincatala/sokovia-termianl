# Council round 1 · IMPROVER · what to integrate next

Checked on `index.html` / `collector.mjs` / `snapshot.json` on 23 Dec 2026. Local load (Playwright, 1600×900): load 310 ms, 1 boot long task 276 ms, no console errors on Today, Macro, Brain · Triangle, Charts. **Speed is not the bottleneck. What holds it back is trust in the data (missing or stale blocks, a calendar that depends on one feed) and the lack of a loop that tells the owner when something changes.** All proposals improve existing screens. None adds a view.

## Ranked proposals

### IMP-1 · Public copy and engine-version check (stale or missing blocks shown, not hidden) — S, low risk
- **Finding:** the `snapshot.json` built today at 11:22 UTC has only 12 docs: `estado, noticias, conflictos, politicas, calendario, macro, poly, sect, ecal, lev, dots, treas`. **`mkt`, `surp`, `gex`, `nowc`, `chain`, `cmdty` and `xhist` are missing.** `treas` is from 18 Dec and `estado`/`noticias` from 20 Dec. So the live DB is being written by an engine older than v43–v46, or those writes are failing. Visitors (and the owner, when the engine is off) see an empty "Biggest moves", no surprise index, no nowcasts, no on-chain data and no curves, with no reason given.
- **Change:**
  - (a) In `collector.mjs`, write `ver: COLLECTOR_SHA` and `at` into `live/estado`.
  - (b) In the page, compare it with `COLLECTOR_SHA` (line 694). If they differ, show one quiet line under the Today header (`tdsrc` in `todayRender`): "Engine is on an older version, restart CONNECT LIVE".
  - (c) Extend `tdHealth` with per-doc age: list missing or stale (>36 h) docs from `live/*` or the snapshot (e.g. "no market closes · treas 5 d old").
  - (d) `tools/build_snap.py`: add `--warn-missing` so the daily one-line report names missing keys instead of failing silently.
- **Benefit:** the owner sees at once that the PC engine needs a restart. Visitors see why a block is empty.
- **Risk:** none on the data path. The text is all that changes.

### IMP-2 · Alert rules on any series (macro, market, regime, divergence) — M, medium risk (noise)
- **Today:** the only user-set alerts are horizontal lines drawn in Charts (`alertCheck`, `GDRAW`). Engine alerts are fixed (2.5σ moves, OI, whales). Nothing alerts on "10Y > 4.75", "core CPI surprise ≥ 1σ", "HMM Stagflation prob > 50 %", "new Triangle divergence" or "VIX z > 2".
- **Change:**
  - Add a rule list `ALR` in localStorage `alr`. Each rule is `{src: id | HL coin | regime | rules, op: cross↑ | cross↓ | z≥ | surprise≥ | prob≥, x, once}`.
  - Add `alrEval()`, called where `MS()` / `S.mkt` / HL ticks / `macro.regime` update. It fires through the existing `addAlert` → toast + `notify` (desktop) + `say`. Each rule fires once per crossing, with re-arm hysteresis.
  - Entry points: a 🔔 on each Macro table row and strip cell, in the Charts watchlist context menu, and the command `ALERT <id> > x`.
  - The rules are listed in Today card 4 "Alerts", which already exists.
- **How pros do it:** Koyfin desktop alerts on price, news, filings and economic data ([v3.66](https://www.koyfin.com/help/release-notes/v3-66-desktop-alerts), [alerts](https://www.koyfin.com/features/alerts/)). TradingView alerts on fundamentals ([doc](https://www.tradingview.com/support/solutions/43000786831/)).
- **Benefit:** the terminal works for the owner while he is away from the screen. This is the single biggest workflow gain.
- **Risk:** spam. Mitigate with hysteresis, at most 1 alert per rule per day, and a mute toggle.

### IMP-3 · Release calendar that survives ForexFactory 429 — M, low-medium risk
- **Today:** `ecalLoad` (collector ~2419) reads only `ff_calendar_thisweek.json`, with a saved-copy fallback. Today "Next 72 h", Triangle `triRows`, consensus `consOf` and `SURP` all hang on that one feed. On Fridays it cannot see next week.
- **Change:**
  - Make an official schedule the backbone. Add an `offcalLoad()` once a day: BLS iCal ([BLS iCal help](https://www.bls.gov/help/hlpical.htm), `schedule/news_release/bls.ics`), BEA release schedule, the FOMC dates already scraped in `dotsLoad`, and the ECB/Eurostat release calendars for the EA series (v43).
  - Merge by title and time in `tdCalendar` / `triRows`. FF only adds forecast and actual.
  - Also fetch `ff_calendar_nextweek.json` once a day (same `politeText`, `cool: 30`).
  - Status line: "consensus: FF saved 09:12 / official schedule OK".
- **Benefit:** the 72 h lookahead and the Triangle never go blank. Monday prints are visible on Friday.
- **Risk:** host access must be checked on the PC (the cloud proxy blocks bls.gov). Title matching needs a small map (reuse `FFM`).

### IMP-4 · Today "Next 72 h" becomes a pre-release card (the Sokovia view beside the consensus) — S/M, low risk
- **Change:** for USD/EUR High-impact rows in `tdCalendar`, join in the data `triRows` already computes:
  - consensus, the Sokovia forecast from `macro.fcst`, the gap in σ of historical surprises, and the record from `TRIFC`;
  - one line on "typical 2Y / SPX move on a 1σ surprise", from the `D.eventos` / `evc` windows in Backtest.
  - Each row links to `#brain/tri`.
- **Benefit:** the morning routine answers "where is my model off consensus today" without opening Brain. The decision-relevant number is on the landing page. It shows levels and scenarios only, with "Not investment advice".
- **Risk:** it is empty until the engine is on v37+ (IMP-1 makes that visible).

### IMP-5 · Engine source resilience and a source health history — M, low risk
- **Google News 429:** the 18 thematic searches go out every cycle. Merge them into about 6 `OR` queries, run them round-robin (one per minute), and push `cool` to 20.
- **GDELT:** serialise all calls (`gdeltJSON`) to at most 1 request every 6 s, and drop the 48 h timeline to once per 30 min.
- **Cboe 403 (`cboeChain`, collector ~2372):** after 3 failures, park it for 6 h, and blank GEX with "Cboe unavailable since …". Do not show the old `gex`. Try the `www.cboe.com` origin / `_SPX` alias once per day.
- **History:** have `status()` keep `lastOk` and `fails` per source in `live/estado`. Sources (`#src`) then shows "last OK 3 h ago" and a 24 h strip.
- **Benefit:** fewer bans, honest blanks, and the source health is visible.
- **Risk:** low. All of this is engine-side and goes through `tools/stamp.py`.

### IMP-6 · "Copy morning note" on Today (text + PNG), optional SOKO draft — S, low risk
- **Change:**
  - Add a button in the Today header. It builds plain text / Markdown from the six cards (`P.rows`, `MV`, `RG.T` changes, `RU`, surprise index, `CL`), adds the data time, and ends with "Not investment advice". It goes through `navigator.clipboard.writeText` (already used by Charts) or `downloads` (as `csvOut` does).
  - Add an optional "Draft with SOKO" that sends that text to the existing Groq drawer for a 150-word paragraph.
  - Nothing is posted anywhere (owner rule).
- **Benefit:** the morning work flows straight into the Sokovia newsletter with no retyping.
- **Risk:** none.

### IMP-7 · One command box, Ctrl+K, with actions — M, medium risk (navigation)
- **Change:**
  - Merge the side-menu search (`searchIndex()`) and the command line (`CMDS`) into one Ctrl+K / `/` palette with fuzzy match (`fscore` exists).
  - Add verbs as well as places: `ALERT`, `CSV`, `PNG`, `THEME`, `EA/US`, `SIZE`, `NOTE`.
  - Show recent items first.
- **Context:** this is DESIGN.md roadmap item 7, and it is the Bloomberg/LSEG "one search box" pattern. It needs `terminal-organizer` to keep `CMDS0`, `SIDE` and the F-bar in step.
- **Benefit:** keyboard-first use. Every feature is two keystrokes away.

### IMP-8 · Trim legacy load (`data.json` seed) — S, low risk
- **Change:** `data.json` (124 KB) loads on every boot. About 44 KB of it is `corr` (only `fx/corr` read it, and that tab was removed in v46). `macro` 19 KB, `mercado`, `noticias` and `calendario` are 16-Dec seeds that the live data / snapshot replace.
  - Keep `eventos`, `cuotas`, `chokepoints`, `fuentes` and `categorias`. Drop the rest after grepping each `D.*` reader.
  - Load `d3.min.js` (280 KB) with `defer`, ahead of the main script.
- **Benefit:** about 60–70 KB less to fetch, and no stale 16-Dec numbers flashing before live data arrives.
- **Risk:** a forgotten `D.x` reader. Grep each key, then run `qa_sweep`.

## Order I would vote for
IMP-1 → IMP-2 → IMP-4 → IMP-3 → IMP-6 → IMP-5 → IMP-7 → IMP-8.
- IMP-1, IMP-4, IMP-6 and IMP-8 are small and can ship in one release.
- IMP-2 and IMP-3 are the "next level" pair: alerts plus a calendar that does not break.
- IMP-5 and IMP-7 come after.
- Left out on purpose: saved layouts (Macro already has `mxlay` / `mxtpl` templates), new screens, and any buy/sell signals.
