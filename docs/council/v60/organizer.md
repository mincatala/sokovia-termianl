# v60 council · terminal-organizer · EDGE and RECORD (25 Dec 2026)

Pau: «in ANALYSIS create an EDGE section for the edge framework (Polymarket included), and judge with the council whether RECORD should go, it looks useless». Read from the code: `SIDE` ANALYSIS = Brain · Backtest · Charts (3 of 7); `SECT.brain` has 7 tabs; RECORD = `trackHTML` → `trackModels` (sections 1-3 + `pitTable`) · `recOil` · `recScn`; 6 links to `#brain/track` (TRIANGLE panel «Full record →», NETWORK «record →», CMDS0 TRACK/RECORD/VALID/SCORE/ACCURACY). Registry: 44 hypothesis ids, 319 trials, 0 promoted, 0 candidates.

## 1 · Verdict on RECORD: remove the tab, keep three pieces in better homes
| Piece | Overlap found | Verdict | New home |
|---|---|---|---|
| 1 · Latest prints (Sokovia frozen vs consensus vs first print, «closer in X of N») | TRIANGLE cards show last print ✓/✗ per model; the tally exists nowhere else | **Keep, move** | EDGE › MODEL HONESTY, under the honest test (it is the only live forward test of the models) |
| 2 · Scorecard (grade, plain words, tests, next forecast) | Grade and next forecast are on every TRIANGLE card; for the 4 PIT models the honest test supersedes it | **Merge** | One table in MODEL HONESTY: PIT models from `FCPIT`, the other models (Fed path, 5y infl, recession, PCE, retail, claims, GDP bridge) as extra rows marked «revised data». Drop «Next forecast / For» (TRIANGLE owns them) |
| 3 · Per-model chart + rolling miss ratio + `trackLast` | `triDetChart` in the TRIANGLE panel already draws first print vs Sokovia vs rule | **Remove** | `trackLast` sentence moves into `triPanel` under its chart; the rolling-ratio chart is dropped (the grade already says it) |
| Honest test (`pitTable`) | none, but buried as a sub-table of a sub-tab | **Keep, move** | EDGE › MODEL HONESTY is its home; TRIANGLE panel keeps its one label line |
| OIL PAPER (`recOil`) | Same books table, equity and chain already in Commodities › OIL MODEL | **Remove** | Commodities › OIL MODEL (home). One row in EDGE › LEDGER: «H41 · rejected · forward paper only → Oil ›» |
| MY SCENARIOS (`recScn`, `scn`) | none; TRIANGLE «yours» is read, not duplicated | **Keep, move** | EDGE › MY FORECASTS. It answers Pau's own question («does my guess predict anything?»): Brier, calibration, hash chain. Kill rule (<10 in 90 days hides it) stays |

Brain goes 7 → 6 tabs. Redirects (nav_check must pass): `#brain/track` → `#edge/honesty` (keep `data-tm` so the model row opens selected); `#brain/track` with `BR.rec==='scn'` → `#edge/mine`; CMDS0 `TRACK RECORD VALID SCORE ACCURACY` → `edge/honesty`; the 2 in-page links (`triPanel`, NETWORK list ~l.4981) → `#edge/honesty`. Remove `REC_C`, `recShow`, the chips, `trackCharts` roll chart, `BRQ.track` (→ `BRQ['edge/honesty']`), the `track` entry in `SECT.brain`.

## 2 · Where EDGE lives
**Recommended (A): new view `v-edge` in ANALYSIS**, order Brain · **Edge** · Backtest · Charts (4 of 7, groups stay 6). Reason in one line: Brain says what the models think now; Edge says what has been tested and how it fared, a different question that Pau asked for by name. No F-key, no letter key. VTAG `edge:'ANALYSIS'`. Mnemonics in CMDS0: `EDGE GATE LEDGER HYP` → `edge`, `HONEST PIT` (+ the 5 RECORD ones) → `edge/honesty`, `MINE SCN` → `edge/mine`, `PMEDGE` → `edge/hyp` with the Polymarket family filter.
`SECT.edge` (4 tabs, each opens with `brQ`):
1. **GATE** (`edge/gate`, default): the gate as a fixed strip with the thresholds of `gate.TH` (DSR ≥ 0.95, PBO ≤ 0.30, boot/placebo p ≤ 0.05, 2 of 3 subperiods, holdout > 0, BH q 0.10), counts (hypotheses, trials, PASS / QUARANTINE / REJECT = promoted / candidate / rejected) and the forward register line (`signals.ndjson`: empty until something passes). No diagram of the 5 layers beyond one line each: the method text lives in `docs/RESEARCH.md`.
2. **LEDGER** (`edge/hyp`): one row per hypothesis H1-H41+ (thesis in one line, family chip: Polymarket · vol · crypto · macro · rates · commodities · FX, OOS Sharpe, DSR, PBO, boot p, placebo p, trials, verdict, reason). Filter by family. Read-only, no position, no «today» output.
3. **MODEL HONESTY** (`edge/honesty`): `pitTable` + merged scorecard + latest prints tally.
4. **MY FORECASTS** (`edge/mine`): `recScn` unchanged.
Data: a static `edge.json` (like `fcpit.json`) written by a new `python -m sokoresearch edge` from `findings/*.json` + `registry/trials.ndjson`, by the `edge-researcher`; no engine, so it works in the public copy. The PyTorch/CPCV framework Pau pasted belongs in `research/` as an extension of `sokoresearch` (gate.py is already the Gatekeeper, trials.ndjson the ledger, signals.py the paper register), not a second `src/` tree; any model it produces enters LEDGER only through the same gate.
**Rule conflict to confirm with Pau:** plan (g) #2 said «no research ledger: rejected findings are never shown». Showing rejected rows here is an audit of the DSR denominator, not a signal; it reverses (g) #2 only on his explicit request. If he prefers the old rule, LEDGER shows counts and the family table, not per-hypothesis rows.
Alternative (B): rename Brain › RECORD to EDGE (same 4 sub-sections as chips). Smaller edit, but Brain stays 7 tabs and mixes «now» with «audit».
Deferred (D): fold Backtest (in-sample catalyst reactions, F8) into EDGE as an EVENT STUDY tab to keep ANALYSIS at 3. Not now: untested, descriptive work would sit next to the gate.

## 3 · Scores (1-5, higher = better; safety = low risk of breaking things)
| Option | Impact | Frequency | Safety | Effort (5 = least) |
|---|---|---|---|---|
| A · new view EDGE, RECORD removed and split | 5 | 3 | 4 | 3 |
| B · Brain tab RECORD renamed EDGE | 4 | 3 | 5 | 4 |
| C · keep RECORD as is and add EDGE | 2 | 2 | 5 | 3 |
| D · Backtest folded into EDGE | 2 | 2 | 3 | 3 |
| RECORD pieces: move honest test + prints | 4 | 3 | 5 | 4 |
| drop scorecard/chart/oil duplicates | 3 | 3 | 4 | 4 |
| move MY SCENARIOS | 3 | 2 | 5 | 5 |
Checks after applying: `node --check` on the main script, `node tools/nav_check.js`, `node tools/brain_smoke.js` (drop its `#br-track` check, add `#v-edge`), local server with no console errors on Today, Macro, Brain · Triangle, Edge and Charts.
