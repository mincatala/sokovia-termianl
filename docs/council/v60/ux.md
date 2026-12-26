# v60 council · ux-inspector · RECORD → EDGE (25 Dec 2026)
Inputs: `index.html` (`trackHTML`, `trackModels`, `pitTable`, `trackLast`, `trackCharts`, `recOil`, `recScn`, `REC_C`, `#br-track`), screenshot `brain-v58/record-primer-dato.png` (public copy), `research/findings/H*.json` (42 files, all `status: rejected`), `research/registry/trials.ndjson` (319 trials).

## 1 · Does a user come back to RECORD? Verdict per block
| Block | Daily use | Duplicated in | Verdict |
|---|---|---|---|
| Fig. 1 Latest prints (Sokovia / consensus / actual / closer) | Low: in the public copy it is 1 row with «—» for Sokovia and «Rebuilt ones closer than consensus: —» (empty state drawn as dashes) | TRIANGLE cards already show «last print vs Sokovia ✓/✗»; Calendar RELEASED rows show actual vs forecast | **Remove**. The ✓/✗ stays on the TRIANGLE card |
| Fig. 2 Scorecard (12 models, grade, plain words, next forecast) | Medium, once per model, then never | Grades + next forecast are on every TRIANGLE card and NETWORK panel | **Move** to EDGE § 5, merged with the honest test (one row per model) |
| Honest test (first print, ALFRED, vs rule / consensus) | Medium: the only place that says «none beats the consensus» | No | **Move** to EDGE § 5 (same table as Fig. 2; mixing revised-data grades A and first-print grades in one column is confusing today: add a «basis» column: first print / revised) |
| Fig. 3 Forecast vs actual + rolling miss ratio | Low | TRIANGLE panel `#tri-dch` (last 36 periods, same series) | **Remove**; the rolling-ratio chart moves into the TRIANGLE panel as a second small chart. TRIANGLE «Full record →» links point to the EDGE row |
| OIL PAPER | Low: the same books table with equity/trades/win/R/PF lives in Commodities › OIL MODEL | Commodities › OIL MODEL | **Remove** the table; EDGE § 4 shows one line per book (forward record) with «Open in Oil ›» |
| MY SCENARIOS (+ «Your numbers in TRIANGLE») | Rare, but it is the only answer to Pau's «¿mi guess tiene algo predecible?» (Brier, calibration, hash chain) | No (TRIANGLE has only the input) | **Keep, move** to EDGE § 6 «Your calls», collapsed `<details>` when empty |
Result: RECORD as a tab disappears. `#brain/track` and commands TRACK/RECORD/SCORE/VALID/ACCURACY redirect to EDGE (where it lives is the organizer's call; suggestion: EDGE takes RECORD's slot so the Brain tab count stays 7, hash `#brain/edge`).

## 2 · EDGE: what Pau must read in < 10 s
Question the screen answers: «Do we have any validated edge today, what is being tested, and why did the rest fail?» Data = one static `edge.json` built by `python -m sokoresearch edge` from `findings/*.json` + `trials.ndjson` + `db/signals.ndjson` (same pattern as `fcpit.json`, so it works in the public copy); header line «Built 25 Dec 12:10 Madrid · 42 hypotheses · 319 trials». The Python framework itself (purged CV, triple barrier, meta-labelling, gate) stays in `research/`; the page only reads its ledger.
- **§ 0 Tiles (one row)**: PASSED 0 · QUARANTINE 0 · REJECTED 42 · IN PAPER 2 · TRIALS 319 (the DSR deflator) · CLOSEST: H40 (DSR 0.71). Zero passed is shown as a plain sentence, not a blank: «No validated edge. Nothing reaches Brain until one passes.» Pattern: model-governance inventory headers (count by lifecycle state, SR 11-7 style).
- **§ 1 Pipeline strip**: Relationship (explore) → Hypothesis registered → Gate (walk-forward OOS net, DSR, PBO, bootstrap, placebo, cost ×2) → Holdout (one shot) → Paper (frozen, hash chain) → Promoted. Count per stage, click filters § 2. Pattern: MLflow model registry stages / QuantConnect research → backtest → paper → live.
- **§ 2 Candidates table** (run-table pattern of MLflow / W&B: one row per experiment, sortable columns, filter chips, saved sort): ID · plain-English idea · family chip (Polymarket, Vol, Macro, Crypto, Oil, Rates) · status chip PASS / QUARANTINE / REJECT · OOS Sharpe net · DSR · PBO · boot p · placebo p · survives cost ×2 ✓/✗ · trials · run date · **why** (one line from `why`). Default sort status, then DSR. Polymarket chip shows H10-H17 together (Pau's question). Thresholds printed in the header row tooltip, the failing cell coloured `--dn`, never hard-coded colours.
- **§ 3 Red flags** (chips per row + count in § 0): IS ≫ OOS Sharpe (> 2×), PBO > 0.5, placebo p > 0.1, edge gone at cost ×1.5, one subperiod carries > 70 % of PnL, needs same-bar execution (H40), holdout already used, DSR falling as trials grow. Pattern: governance «findings» list and W&B alerts; flags computed in the builder, not the page.
- **§ 4 Forward record / paper**: one row per frozen signal and paper book (oil original, oil v2, `signals.ndjson`): days live, n, live Sharpe or hit rate vs the backtest band, hash chain ✓, link to its home. Pattern: QuantConnect live vs backtest overlay.
- **§ 5 Forecast models**: the merged Scorecard + Honest test (grade, basis, n, Sokovia miss, rule, consensus, calls the surprise). Row click → TRIANGLE panel.
- **§ 6 Your calls**: MY SCENARIOS form, Brier, calibration, TRIANGLE overrides scored.
Panel on row click (right, Esc closes): gate checklist ✓/✗ with each threshold, subperiod Sharpe bars, link to `research/findings/<id>.md`, re-test date (e.g. H28 «with 2027 data»). Keyboard: ↑/↓ in the table, Enter opens. «Not investment advice» in the footer.

## 3 · Smaller issues seen in RECORD today (fix only if RECORD stays)
1. `#brain/track` Fig. 1 · empty state is dashes, not `emptyState()`. 2. Scorecard «Grade» mixes first-print and revised bases without saying so per row. 3. `recShow` hides MY SCENARIOS after 90 days with < 10 entries: a tab that vanishes is surprising.

## 4 · Scores (1-5)
| Item | Impact | Frequency | Safety | Effort (5 = small) |
|---|---|---|---|---|
| Remove RECORD tab, redirect hashes/commands | 3 | 3 | 5 | 5 |
| Fig. 3 + Fig. 1 + OIL PAPER removed (duplicates) | 3 | 3 | 5 | 5 |
| EDGE § 0-3 from static `edge.json` | 5 | 3 | 4 | 3 |
| EDGE § 4 paper/forward record | 4 | 3 | 4 | 3 |
| § 5-6 moved from RECORD | 3 | 2 | 4 | 4 |
