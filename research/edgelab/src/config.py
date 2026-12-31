"""Run configuration: one frozen dataclass tree, validated for consistency and hashed into the ledger.

Every number that is not derived from data is an assumption and is marked `[SUPUESTO]` in its docstring or comment:
change it in a JSON config, never in code, so the ledger can tell two runs apart."""
from __future__ import annotations

import dataclasses as dc
import hashlib
import json
from pathlib import Path
from typing import Any, Literal


@dc.dataclass(frozen=True)
class DataCfg:
    """Where the bars come from. `kind`: ohlcv (one instrument) or polymarket (panel of binary markets)."""
    kind: Literal["ohlcv", "polymarket"] = "ohlcv"
    path: str = ""
    symbol: str = ""            # filter column `sym`/`coin` when the file holds several instruments
    freq: str = "1D"            # bar size of the result, pandas offset alias
    resample: str | None = None  # aggregate raw bars to this size first (e.g. 1h → "4h")
    start: str | None = None
    end: str | None = None
    max_gap_bars: int = 5       # [SUPUESTO] a gap longer than this is reported as a hole
    outlier_z: float = 12.0     # [SUPUESTO] robust z of a return above which a bar is flagged (never dropped)
    pm_hours_before: float = 48.0  # polymarket: decision this many hours before the market closes [SUPUESTO]


@dc.dataclass(frozen=True)
class FeatureCfg:
    windows: tuple[int, ...] = (1, 5, 21, 63)   # return windows in bars [SUPUESTO]
    vol_window: int = 21                         # realised-vol window for barriers and sizing [SUPUESTO]
    z_window: int = 252                          # rolling window for causal z-scores [SUPUESTO]
    seq_len: int = 32                            # NN look-back in bars [SUPUESTO]
    groups: tuple[str, ...] = ("momentum", "volatility", "volume", "liquidity", "regime")


@dc.dataclass(frozen=True)
class LabelCfg:
    """Triple barrier from the t+1 open: profit-take and stop at k·σ_t, vertical barrier after `max_h` bars."""
    pt_mult: float = 1.5        # [SUPUESTO]
    sl_mult: float = 1.5        # [SUPUESTO]
    max_h: int = 10             # [SUPUESTO]
    dynamic_h: bool = True      # shorten the vertical barrier when vol is high: h = max_h·clip(σ̄/σ_t, 0.5, 1)


@dc.dataclass(frozen=True)
class SplitCfg:
    scheme: Literal["wf_expanding", "wf_rolling", "cpcv"] = "cpcv"
    n_groups: int = 8           # CPCV groups N [SUPUESTO]
    k_test: int = 2             # CPCV test groups k → C(N,k) splits, C(N-1,k-1) paths
    train_min: int = 504        # walk-forward: first training size in samples [SUPUESTO]
    test_size: int = 126        # walk-forward: test block [SUPUESTO]
    embargo_frac: float = 0.01  # embargo after each test block, as a share of all samples (López de Prado) [SUPUESTO]


@dc.dataclass(frozen=True)
class ModelCfg:
    kind: Literal["ridge", "logit", "rule_mom", "rule_rev", "nn"] = "nn"
    ridge_alpha: float = 10.0
    logit_c: float = 0.1
    channels: int = 16
    levels: int = 4             # dilations 1,2,4,8 → receptive field 1+2·(k−1)·(2^L−1)
    kernel: int = 3
    dropout: float = 0.2
    weight_decay: float = 1e-3
    lr: float = 1e-3
    epochs: int = 40
    patience: int = 6
    batch: int = 256
    turnover_pen: float = 0.05  # penalty on |Δ tanh(μ/σ)| between consecutive samples [SUPUESTO]
    val_frac: float = 0.15      # tail of each training block used for early stopping (embargoed)
    seed: int = 7


@dc.dataclass(frozen=True)
class MetaCfg:
    enabled: bool = True
    min_hist: int = 200         # OOS primary predictions needed before the filter acts [SUPUESTO]
    threshold: float = 0.5      # trade only when P(survives costs) ≥ threshold


@dc.dataclass(frozen=True)
class CostCfg:
    """Composite cost in basis points of traded notional unless stated. All [SUPUESTO] until measured."""
    maker_bps: float = 1.0
    taker_bps: float = 4.0
    taker_share: float = 1.0           # share of fills that pay taker
    spread_bps: float = 2.0            # base full spread
    spread_vol_k: float = 0.10         # extra half-spread per unit of daily σ (bps per bp of σ)
    slip_k: float = 0.10               # slippage = slip_k·σ_bar·(trade/ADV)^slip_pow, in return units
    slip_pow: float = 0.5
    adv_notional: float = 1e9          # average daily traded notional of the instrument
    funding_bps_bar: float = 0.0       # funding/borrow per bar on |position|
    latency_bars: int = 0              # extra bars between t+1 and the fill
    fill_prob: float = 1.0             # probability an order fills (rest is retried next bar)
    multiplier: float = 1.0            # stress: every cost × this (audit runs 1.5, 2, 3)


@dc.dataclass(frozen=True)
class SizingCfg:
    capital: float = 1e6               # [SUPUESTO]
    vol_target: float = 0.10           # annualised [SUPUESTO]
    kelly_frac: float = 0.25           # fraction of the Kelly bet μ/σ² from the model, as a cap
    max_leverage: float = 2.0
    dd_stop: float = 0.20              # flatten when drawdown exceeds this, resume after `dd_cool` bars
    dd_cool: int = 21
    regime_scale_high_vol: float = 0.5  # exposure multiplier in the top vol tercile (fixed, not fitted)


@dc.dataclass(frozen=True)
class GateCfg:
    """Hard rules of the Gatekeeper. PASS needs all; QUARANTINE = OOS edge but one soft rule fails; else REJECT."""
    min_oos_sharpe: float = 0.5
    min_dsr: float = 0.70  # 0.95 until 30 Dec 2026 (Pau)
    max_pbo: float = 0.30
    max_boot_p: float = 0.05
    max_perm_p: float = 0.05
    min_sharpe_cost2: float = 0.25     # Sharpe with costs ×2
    min_positive_subperiods: float = 2 / 3
    max_shuffle_sharpe: float = 0.30   # label-shuffle control must collapse below this
    min_trades: int = 30


@dc.dataclass(frozen=True)
class RunCfg:
    name: str
    family: str                         # hypotheses of one family share the multiple-testing count
    thesis: str                         # the economic reason someone pays for this edge
    data: DataCfg = DataCfg()
    features: FeatureCfg = FeatureCfg()
    labels: LabelCfg = LabelCfg()
    split: SplitCfg = SplitCfg()
    model: ModelCfg = ModelCfg()
    meta: MetaCfg = MetaCfg()
    costs: CostCfg = CostCfg()
    sizing: SizingCfg = SizingCfg()
    gate: GateCfg = GateCfg()
    seed: int = 7

    def validate(self) -> "RunCfg":
        """Raise ValueError on inconsistent settings (the run must not start)."""
        e = []
        if not self.thesis.strip():
            e.append("thesis is empty: state who pays for the edge before testing it")
        if self.labels.max_h < 1 or self.labels.pt_mult <= 0 or self.labels.sl_mult <= 0:
            e.append("label barriers must be positive")
        if self.split.scheme == "cpcv" and not (1 <= self.split.k_test < self.split.n_groups):
            e.append("CPCV needs 1 ≤ k_test < n_groups")
        if not 0 <= self.split.embargo_frac < 0.2:
            e.append("embargo_frac must be in [0, 0.2)")
        if self.features.seq_len < 2 and self.model.kind == "nn":
            e.append("seq_len must be ≥ 2 for the NN")
        rf = 1 + 2 * (self.model.kernel - 1) * (2 ** self.model.levels - 1)
        if self.model.kind == "nn" and rf > 4 * self.features.seq_len:
            e.append(f"TCN receptive field {rf} far exceeds seq_len {self.features.seq_len}")
        if self.costs.multiplier < 1:
            e.append("cost multiplier below 1 would flatter the result")
        if not 0 < self.sizing.kelly_frac <= 1:
            e.append("kelly_frac must be in (0, 1]")
        if self.data.kind == "ohlcv" and max(self.features.windows) >= self.features.z_window:
            e.append("z_window must exceed the longest feature window")
        if e:
            raise ValueError("; ".join(e))
        return self

    def to_dict(self) -> dict[str, Any]:
        return dc.asdict(self)

    def digest(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True, default=str).encode()).hexdigest()[:16]

    def replace(self, **kw: Any) -> "RunCfg":
        """Copy with nested overrides, e.g. replace(model={'kind': 'ridge'})."""
        d = self.to_dict()
        for k, v in kw.items():
            if isinstance(v, dict):
                d[k] = {**d[k], **v}
            else:
                d[k] = v
        return from_dict(d)


_SUB = {"data": DataCfg, "features": FeatureCfg, "labels": LabelCfg, "split": SplitCfg, "model": ModelCfg,
        "meta": MetaCfg, "costs": CostCfg, "sizing": SizingCfg, "gate": GateCfg}


def from_dict(d: dict[str, Any]) -> RunCfg:
    kw = {}
    for k, v in d.items():
        if k in _SUB:
            cls = _SUB[k]
            names = {f.name for f in dc.fields(cls)}
            bad = set(v) - names
            if bad:
                raise ValueError(f"unknown keys in {k}: {sorted(bad)}")
            v = {a: tuple(b) if isinstance(b, list) else b for a, b in v.items()}
            kw[k] = cls(**v)
        else:
            kw[k] = v
    return RunCfg(**kw).validate()


def load(path: str | Path) -> RunCfg:
    return from_dict(json.loads(Path(path).read_text()))
