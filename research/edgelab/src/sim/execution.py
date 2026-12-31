"""Bar-level execution simulator with strict t → t+1 timing, composite costs and risk-bounded sizing.

Timing: a signal computed at the close of bar t becomes a target position that is traded at the OPEN of bar
t+1+latency. The position then earns open→open returns (so the bar on which the order fills earns from its open).
An order fills with probability `fill_prob` (deterministic RNG); an unfilled order is retried on the next bar.

Cost per trade (fraction of notional traded):
    fee        = taker_share·taker + (1−taker_share)·maker
    half_spr   = (spread_bps/2 + spread_vol_k·σ_bar[bps]) / 1e4
    slippage   = slip_k·σ_bar·(|Δnotional| / ADV_per_bar)^slip_pow        (square-root impact law)
    funding    = funding_bps_bar/1e4 per bar on |position|
all × `multiplier` (the audit stresses 1.5, 2, 3).

Sizing at decision t: w = clip(kelly_frac·μ/σ²_label, ±L) mapped to a vol-target weight:
    w_t = sign(μ)·min(|μ|/σ² · kelly_frac, 1) · (vol_target / σ_ann,t) · regime_scale, |w| ≤ max_leverage.
Drawdown stop: equity below (1 − dd_stop)·peak → flat for `dd_cool` bars, then peak resets."""
from __future__ import annotations

import dataclasses as dc

import numpy as np
import pandas as pd

from ..config import CostCfg, SizingCfg


@dc.dataclass
class SimResult:
    ret: pd.Series          # net return per bar on capital
    gross: pd.Series
    pos: pd.Series          # held weight per bar
    cost: pd.Series
    trades: int
    turnover: float         # mean |Δw| per bar
    stopped_bars: int

    def summary(self, bars_per_year: float) -> dict:
        r = self.ret.to_numpy()
        act = r[self.pos.to_numpy() != 0]
        sd = r.std(ddof=1)
        eq = np.cumprod(1 + r)
        dd = float((eq / np.maximum.accumulate(eq) - 1).min()) if len(eq) else 0.0
        return {"sharpe": float(r.mean() / sd * np.sqrt(bars_per_year)) if sd > 0 else 0.0,
                "ann_ret": float(np.mean(r) * bars_per_year), "ann_vol": float(sd * np.sqrt(bars_per_year)),
                "max_dd": dd, "trades": self.trades, "turnover": self.turnover,
                "hit": float(np.mean(act > 0)) if len(act) else float("nan"),
                "cost_share": float(self.cost.sum() / max(abs(self.gross.sum()), 1e-12)),
                "exposure": float(np.mean(self.pos.to_numpy() != 0)), "stopped_bars": self.stopped_bars}


def target_weights(mu: np.ndarray, sd: np.ndarray, sigma_bar: np.ndarray, bars_per_year: float, s: SizingCfg,
                   regime_high_vol: np.ndarray | None = None) -> np.ndarray:
    """Decision-time target weight per row (NaN mu → flat)."""
    mu = np.nan_to_num(mu)
    kelly = np.clip(s.kelly_frac * mu / np.maximum(sd, 1e-9) ** 2, -1, 1)  # bounded fractional Kelly, as conviction
    conv = np.sign(kelly) * np.minimum(np.abs(kelly) / max(s.kelly_frac, 1e-9), 1.0)
    vt = s.vol_target / np.maximum(sigma_bar * np.sqrt(bars_per_year), 1e-6)
    w = conv * vt
    if regime_high_vol is not None:
        w = np.where(regime_high_vol, w * s.regime_scale_high_vol, w)
    return np.clip(np.nan_to_num(w), -s.max_leverage, s.max_leverage)


def simulate(df: pd.DataFrame, target: pd.Series, sigma_bar: pd.Series, c: CostCfg, s: SizingCfg,
             bars_per_year: float, seed: int = 0) -> SimResult:
    """df: bars with `open`, `volume`; target: weight decided at the close of each bar (NaN = keep flat).
    Returns per-bar net returns. Bars after the last open have no return and are dropped."""
    o = df["open"].to_numpy(float)
    n = len(df)
    oo = np.r_[o[1:] / o[:-1] - 1, np.nan]  # return from open[i] to open[i+1], earned by the weight held at open[i]
    tgt = np.nan_to_num(target.reindex(df.index).to_numpy(float))
    sig = np.nan_to_num(sigma_bar.reindex(df.index).to_numpy(float), nan=np.nanmedian(sigma_bar))
    if "volume" in df and df["volume"].notna().mean() > 0.5:
        adv = (df["volume"] * df["close"]).rolling(20, min_periods=5).mean().shift(1).bfill().to_numpy(float)
    else:
        adv = np.full(n, c.adv_notional / max(bars_per_year / 252, 1))
    rng = np.random.default_rng(seed)
    lat = 1 + c.latency_bars
    held = np.zeros(n)
    cost = np.zeros(n)
    gross = np.zeros(n)
    w, eq, peak, cool, stopped, trades = 0.0, 1.0, 1.0, 0, 0, 0
    pending = 0.0
    fee = (c.taker_share * c.taker_bps + (1 - c.taker_share) * c.maker_bps) / 1e4
    for i in range(n):
        if i >= lat:
            pending = tgt[i - lat]  # decision at close of bar i−lat executes at open of bar i
        if cool > 0:
            pending, cool = 0.0, cool - 1
            stopped += 1
            if cool == 0:
                peak = eq
        if pending != w and rng.random() <= c.fill_prob:
            dw = pending - w
            notional = abs(dw) * s.capital * eq
            half = (c.spread_bps / 2 + c.spread_vol_k * sig[i] * 1e4) / 1e4
            slip = c.slip_k * sig[i] * (notional / max(adv[i], 1.0)) ** c.slip_pow
            cost[i] += abs(dw) * (fee + half + slip) * c.multiplier
            w = pending
            trades += 1
        held[i] = w
        if not np.isfinite(oo[i]):
            continue
        cost[i] += abs(w) * c.funding_bps_bar / 1e4 * c.multiplier
        gross[i] = w * oo[i]
        eq *= 1 + gross[i] - cost[i]
        peak = max(peak, eq)
        if cool == 0 and eq < (1 - s.dd_stop) * peak:
            cool = s.dd_cool
    ok = np.isfinite(oo)
    idx = df.index[ok]
    net = gross - cost
    turnover = float(np.mean(np.abs(np.diff(held[ok], prepend=0.0))))
    return SimResult(pd.Series(net[ok], idx), pd.Series(gross[ok], idx), pd.Series(held[ok], idx),
                     pd.Series(cost[ok], idx), trades, turnover, stopped)


def simulate_binary(p: np.ndarray, y: np.ndarray, edge: np.ndarray, sd: np.ndarray, s: SizingCfg, c: CostCfg,
                    bank: float = 10_000.0) -> dict:
    """Polymarket-style bets: buy Yes at p (+ half spread) when edge > 0, buy No at 1−p when edge < 0.
    Stake = kelly_frac·Kelly fraction of the bankroll, capped at 5 % [SUPUESTO]; payout 1 per share."""
    half = c.spread_bps / 2 / 1e4 * c.multiplier  # here spread_bps is in price cents ×100 (100 bps = 1 cent)
    fee = c.taker_bps / 1e4 * c.multiplier
    pnl = np.zeros(len(p))
    for i in range(len(p)):
        if not np.isfinite(edge[i]) or edge[i] == 0:
            continue
        q = np.clip(p[i] + edge[i], 0.01, 0.99)
        if edge[i] > 0:
            price, win = min(p[i] + half, 0.99), y[i] == 1
            prob = q
        else:
            price, win = min(1 - p[i] + half, 0.99), y[i] == 0
            prob = 1 - q
        b = (1 - price) / price
        f = max(0.0, (prob * (b + 1) - 1) / b) * s.kelly_frac
        f = min(f, 0.05)
        if f <= 0:
            continue
        stake = f * bank
        pnl[i] = stake * (b if win else -1) - stake * fee
    return {"pnl": pnl, "bets": int(np.sum(pnl != 0))}
