# EdgeLab · discover, validate and govern candidate edges

Deterministic, auditable pipeline for multichannel financial series (OHLCV bars, and a panel of Polymarket binary
markets). Python 3.11+, PyTorch (CPU is enough), NumPy, pandas, SciPy. Every run, failed or not, is appended to a
hash-chained ledger; only a **PASS** may reach the terminal, and only through the `terminal-organizer`.

```
research/edgelab/
  configs/                  one JSON per hypothesis (every number not given by data is marked [SUPUESTO] in src/config.py)
  src/config.py             frozen dataclasses, validate(), digest()
  src/ledger.py             JSONL ledger, SHA-256 chain, data/code/config hashes, trials per family
  src/data/ingest.py        schema, UTC, duplicates, holes, robust outlier flags (never dropped), Polymarket panel
  src/data/features.py      causal features, triple barrier from the t+1 open, uniqueness weights, purge/embargo, scaler
  src/splits.py             walk-forward (expanding/rolling) and CPCV with index traces and backtest paths
  src/models/baselines.py   ridge, L2 logistic, momentum and reversal rules
  src/models/nn_edge.py     causal gated TCN + local attention, Gaussian NLL (mean + variance), turnover penalty
  src/models/meta_filter.py meta-labeling on settled out-of-sample outcomes only
  src/sim/execution.py      t decision → t+1(+latency) fill, fees, vol-dependent spread, √ impact, funding, missed fills,
                            vol target, capped fractional Kelly, leverage cap, drawdown stop; Polymarket bet simulator
  src/audit/leakage_tests.py future invariance, label alignment, split overlap, block-shuffled labels
  src/audit/stats_tests.py  Sharpe, PSR, DSR, stationary bootstrap, block permutation, White RC, Hansen SPA, PBO, Gatekeeper
  src/pipeline.py           CLI: discover · audit · ablate · report
  tests/                    pytest: causality, non-overlap, statistics, ledger chain
  ledger/runs.jsonl         the ledger (append only; `ledger.verify()` checks the chain)
```

## Run

Data lives in the research database (`$SOKO_DB`, default `~/.terminal-geomacro/db`, files under `hist/`, filled by
`python -m sokoresearch backfill`). From `research/edgelab`:

```bash
pip install torch numpy pandas scipy pyarrow pytest
python -m pytest -q tests                                   # causality + non-overlap + statistics (20 tests)
python -m src.pipeline discover --config configs/btc_1d.json   # every model on the same purged folds, logged as trials
python -m src.pipeline audit    --config configs/btc_1d.json   # + leakage, controls, cost stress, DSR/SPA/PBO → verdict
python -m src.pipeline ablate   --config configs/btc_1d.json   # without each feature group, without meta, without regime
python -m src.pipeline audit    --config configs/spy_1d.json
python -m src.pipeline audit    --config configs/polymarket.json        # panel: market, favourite-longshot, ridge, logit
python -m src.pipeline audit    --config configs/polymarket_fresh.json  # same model, disjoint sample (confirmation)
python -m src.pipeline audit    --config configs/btc_1d.json --model ridge --seed 11   # overrides (each is a new trial)
python -m src.pipeline report   # → ../../edge.json (Edge screen) + reports/edgelab_report.md
```

## Flow of one audit

1. Load and validate bars (UTC, duplicates, holes, OHLC sanity, outliers flagged).
2. Causal features (bars ≤ t), triple-barrier labels from open[t+1], sample uniqueness weights.
3. Folds (CPCV C(N,k) or walk-forward) with purging of overlapping labels and an embargo.
4. For every variant (rules, ridge, logit, TCN): scaler fitted on the training rows, fit, predict the test rows.
5. Position = sign(μ)·min(Kelly conviction, 1)·vol target, ×0.5 in the top vol tercile, × meta-filter gate.
6. Execution simulator, t+1 open, composite costs → net returns over the out-of-sample span only.
7. Controls: future invariance, label alignment, split overlap, block-shuffled labels, one-bar future leak.
8. Costs × 1.5 / 2 / 3, DSR over all trials of the family in the ledger, PSR, bootstrap, block permutation,
   White RC and SPA across variants, PBO (CSCV on weekly variant returns), three subperiods.
9. Gatekeeper → PASS / QUARANTINE / REJECT, appended to the ledger with every number and reason.

## Gatekeeper (src/config.py `GateCfg`)

REJECT on any hard failure: OOS Sharpe < 0.5, < 30 trades, shuffled-label Sharpe > 0.3, features move when the future
changes, Sharpe at 2× costs < 0.25, label misalignment or split overlap. QUARANTINE when only soft rules fail: DSR < 0.95,
PBO > 0.3, bootstrap or permutation p > 0.05, SPA p > 0.05, fewer than 2 of 3 subperiods positive. PASS otherwise.

## Red flags (the model is lying)

| What you see | Usual meaning |
|---|---|
| OOS Sharpe ≥ in-sample, or > 2-3 on daily bars | leakage or tiny sample |
| shuffled-label control still profitable | pipeline artefact (alignment, a future column) |
| a feature known only later (lifetime volume, revised data, 16:00 close for a 15:55 decision) | look-ahead |
| a deliberate one-bar future shift barely helps | pipeline blind to timing; other controls prove little |
| Sharpe collapses at 1.5-2× costs, edge per trade of a few bps | the edge is the spread |
| one subperiod carries the result | one episode, not a regularity |
| DSR low with a decent Sharpe | best of many trials |
| PBO > 0.3 | selection, not skill |
| beats zero but not the simple rule (long only, momentum, the price) | risk premium or base rate, not edge |
| high hit rate, money lost on a few trades | short-volatility payoff |
| zero purged/embargoed rows, or train and test overlap | labels leak the answer |

## First results (25 Dec 2026)

| Run | Verdict | OOS Sharpe | DSR | PBO | Note |
|---|---|---|---|---|---|
| E1 BTC daily, TCN | REJECT | −0.21 | 0.11 | 0.64 | no variant works; ablation: dropping the meta filter or liquidity "helps" by ~0.5, within noise |
| E2 SPY daily, TCN | REJECT | +0.58 | 0.84 | 0.10 | shuffled labels earn 0.59 and block permutation p 0.81: it is the equity premium (long beta), not timing |
| E3 Polymarket 48 h before close | QUARANTINE | +2.18 | 0.73 | 0.31 | first run with lifetime volume as a feature gave 3.2 (look-ahead, kept in the ledger); favourite-longshot table alone 1.82 |
| E3b same model, disjoint 12,000 markets | QUARANTINE | +1.49 | 0.27 | 0.19 | favourite-longshot 2.67; positive in both samples but DSR, bootstrap and SPA fail; prices are 12-hour last trades, so the real ask may eat it (see H13) |

Assumptions to replace with measurements before any paper trading: costs (`CostCfg`), the 1-cent Polymarket half
spread, 48 h decision time, vol target and Kelly fraction.
