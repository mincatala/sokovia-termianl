# Level-up · EDG (edge researcher)

**One idea: an evidence ledger as the spine of the terminal. No claim without a receipt.**

## What it is
Every grade, predictive sentence, alert, divergence rule, forecast band and SOKO statement points to one entry in a single machine-readable ledger (`evidence.json`). The research pipeline generates it from `research/registry/trials.ndjson`, `research/findings/*.json`, `fcpit.json`/`fchist` and `db/signals.ndjson`. Each entry carries a status (A / B / C / rejected / untested / forward test running, with its end date), its benchmark (naive, consensus, market) and trial count.

The page renders one small badge from it everywhere. A build check, `tools/evid_check.js` (alongside `nav_check`), fails when:
- a claim has no entry;
- a rejected entry still feeds Today, Alerts, the morning note or SOKO;
- the ledger is older than any findings file.

The signal register then scores the terminal's own forward claims (TRIANGLE forecasts, expected-move bands, rule triggers) in one scorecard.

## Why it lifts the whole terminal
A professional's first question about any number is «how much should I trust this?». Today the answer lives in five places that drift apart: static grades, hand-written method notes, a stale `edge.json`, predictive sentences in `rulesEval` and SOKO's prompt. B2, B3, B4 and B12 are symptoms of that drift; fix the source and they stop recurring. It also enforces «only validated signals in Brain» mechanically, not by council review.

## What it replaces or removes
- The hand-kept `EVID` notes and the static grades.
- `edge.json`: EDGE becomes a view of the ledger.
- The predictive sentences on rejected rules.
- The «A» grades that fall back silently to the naive benchmark.

No new screen.

## Effort
M-L: pipeline export S-M, badge plus ~40 call sites M, `evid_check` S. Gate thresholds unchanged.

## How we would know it worked
- `evid_check`: 0 untagged claims, 0 rejected claims on Today, Alerts or SOKO, every release.
- The ledger is never older than the newest findings file.
- After 3 months the scorecard shows realised hit rates next to stated grades; an A that fails is downgraded automatically.

Not investment advice.
