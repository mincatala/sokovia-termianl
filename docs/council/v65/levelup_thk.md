# Level-up · THK (usefulness and truth)

## One big idea: every claim carries its receipt
The terminal shows grades, divergences, forecasts, regime odds, «edge» status and empty states. Each decides its own truth in its own code, and today they contradict the research (rejected rules as alerts, naive A grades, a stale EDGE).

Proposal: grow v57's `EVID` registry from an optional badge into a mandatory **claims layer**. Every number or sentence that says something about the future, or about data quality, goes through one function, `claim(id, value)`. It returns the value with a badge from one register (`claims.json`, built by engine and research):
- **Source and as-of**, with source health (`live/health`).
- **Evidence**: promoted · candidate · rejected · descriptive.
- **Benchmark and grade** (consensus, market or naive).
- **Live record**: frozen point in time, scored after its horizon.

Enforced in code: no badge, no display; a rejected claim shows as data, never as a «why»; no benchmark, grade «—».

## Why it lifts the whole terminal
A professional trader's first question on any screen is «can I trust this number, and how much?». Today only memory of the research answers it. With receipts every screen answers it the same way, SOKO cites the same register, and new models arrive already honest.

## What it replaces or removes
- `EVID`/`evB` as a separate opt-in registry, the `fcGrade` fallbacks, the hand-built `edge.json`, separate freeze logs (`trifc`, `fclog`, the `oilXR` scoring) and the generic «Waiting for the engine…».
- Unpromoted predictive sentences.
- No new screen: EDGE becomes the register's index.

## Effort
L, three steps:
1. Register plus badge on TRIANGLE and the divergences (B2 and B3).
2. Health and as-of (B5).
3. Freeze and score shared with the expected move (B7).

## How we would know it worked
- `tools/claim_check.js` fails when any displayed forward-looking item lacks a register entry. Target 100 %.
- No rejected finding appears in Today, Alerts, the morning note or SOKO's context.
- After 3 months, published calibration: 68 % bands hit 62-74 %, and grades hold against their benchmark.

Not investment advice.
