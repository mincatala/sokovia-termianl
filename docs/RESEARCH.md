# Research: database and the edge workflow

The terminal collects a lot of data. This is how it is kept over time and how an idea becomes, or does not
become, part of the terminal. The rule: **only a result that passes the gate is integrated, and the
terminal-organizer decides where it goes.** Not investment advice.

## 1. Database (on the PC, never in the repo)

```
~/.terminal-geomacro/db/
  raw/<type>/<UTC day>.ndjson.gz   written by collector.mjs (v45), append only
  pq/<type>/<UTC day>.parquet      python -m sokoresearch compact
  hist/<dataset>.parquet           python -m sokoresearch backfill <name|all>
```

* **Point in time.** Every row carries `tk`, the UTC time we knew the value. Backfills also carry `ts`, the
  time the value refers to, and a conservative `tk` (daily data: end of the day plus a lag). Research code joins
  on `tk` only (`bt.asof`). Revisions are new rows; nothing is overwritten. Official macro vintages stay in
  `official.json` as before.
* **What the engine records** (`REC_T` in `collector.mjs`, minimum gap per key, and only when something changed):
  Hyperliquid context per market (mark, funding, OI, volume) every 5 min; the whole Hyperliquid catalogue with
  funding and OI hourly; liquidations as they come; leverage, GEX, Polymarket and US rates every 15 min;
  Treasury, sectors, on-chain and the calendar hourly; nowcasts, dots and macro on every new value; `mkt` every
  6 h. A few MB a day. `"rec": false` in config.json turns it off.
* **Backfills** (free history): DefiLlama stablecoins (2017+), Coin Metrics price/mcap/MVRV, Hyperliquid funding
  (2023+) and 1 h candles, Binance funding and 8 h klines (2019+), spot ETF flows from the engine's `chain.json`.
* **Query:** `python -m sokoresearch sql "select coin, avg(funding) from raw_hluniv group by 1 order by 2 desc limit 10"`.
  Views: `raw_<type>` and `hist_<dataset>`.

Setup once on the PC: `pip install -r research/requirements.txt`, then `cd research` and
`python -m sokoresearch backfill all`.

## 2. Hypotheses are registered before they are tested

One file per idea in `research/hypotheses/<id>.toml`: hypothesis, who pays for it (if nobody, it is not an edge),
data, universe, horizons, costs, benchmark. Write it first; the gate refuses an unregistered id.

## 3. The test (`research/sokoresearch`)

* `bt.backtest`: a position decided at t is held from t+1 (`delay`), costs on every change of position
  (`COSTS_BPS` per venue), funding carried on perps. Timing signals are measured against buy and hold scaled by
  the strategy's own past exposure, so a long-only signal does not get credit for the market's drift.
* `bt.wf_select`: walk-forward, expanding window, purged by the label horizon plus an embargo. Each fold picks
  the configuration on its train window only.
* The last 365 days (180 for short histories) are a **holdout**, opened once per hypothesis and only if the
  research stage passes. After that the hypothesis needs data newer than that run.
* Every configuration ever run is a trial in `research/registry/trials.ndjson` (in the repo, so the count cannot
  be reset). The Deflated Sharpe Ratio uses all of them: trying more variants makes passing harder.
* `research/tests/test_lookahead.py` proves the conventions (no peeking in `asof`, same-bar signals have no edge
  after the delay, costs, purging, the gate rejects noise, compaction survives a crash). Run it after any change.

## 4. The gate (fixed thresholds, `gate.TH`)

| Stage | Pass if |
|---|---|
| Research (OOS, net) | DSR ≥ 0.95 · PBO ≤ 0.30 · Sharpe > 0 · ≥ 2 of 3 subperiods > 0 · bootstrap p ≤ 0.05 · placebo p ≤ 0.05 |
| Holdout | net Sharpe of the research-chosen config > 0 |
| Family | Benjamini-Hochberg, q = 0.10, over every hypothesis tested (`status`) |

`python -m sokoresearch test <id>` writes `research/findings/<id>.md|json`. `python -m sokoresearch status`
lists them all after the FDR. Outcomes: `rejected` (with the reason), `candidate`, `promoted`.

## 5. From «promoted» to the terminal

1. Paper trading first: the engine computes the signal live and the terminal logs it against what happens,
   like `trifc` does for forecasts. No money and no recommendations: scenarios with levels only.
2. Before any screen work, the **terminal-organizer** agent reads the finding and decides where it lives
   (usually a row or a line in an existing panel, e.g. Brain › TRIANGLE or Machines), what it replaces, and its
   mnemonic. Nothing is added for its own sake; a finding that does not change a decision is not shown.
3. Then the normal checks in `CLAUDE.md` and an artifact update.

Rejected results stay in `findings/` so nobody re-tests them without counting the trials.

## 6. Order of work

Funding crowding (H1) and liquidity (H2, H2b) first because their history is free. Then macro surprises against
`macro.fcst`, regime × trend, Polymarket against the 2y, GEX and liquidations once the recorder has months of
them. Machine learning (regularised linear → gradient boosting → neural nets, meta-labelling on surviving
signals) only after a simple version has passed the gate, and through the same gate.
