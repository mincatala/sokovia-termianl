"""Meta-labeling: a light logistic model that estimates P(the primary signal's trade is profitable net of costs).

No leakage: it is trained only on primary OOS predictions whose labels were already settled (t1 < decision time of
the row being filtered), so it walks forward through the OOS record in time order and never sees its own future.
Inputs: |μ|/σ of the primary, σ, regime descriptors. Output multiplies the position by 1 (trade) or 0 (skip)."""
from __future__ import annotations

import numpy as np

from .baselines import Logit


class MetaFilter:
    def __init__(self, min_hist: int = 200, threshold: float = 0.5, refit_every: int = 50):
        self.min_hist, self.threshold, self.refit_every = min_hist, threshold, refit_every

    @staticmethod
    def inputs(mu: np.ndarray, sd: np.ndarray, regime: np.ndarray) -> np.ndarray:
        conf = np.abs(mu) / np.maximum(sd, 1e-9)
        return np.c_[conf, np.log(np.maximum(sd, 1e-9)), regime]

    def run(self, order: np.ndarray, t1: np.ndarray, M: np.ndarray, won_net: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """order: OOS row positions sorted by time; M: meta inputs per row; won_net: 1 if the primary trade made money
        after costs. Returns (gate 0/1, probability) aligned with `order`."""
        gate = np.ones(len(order))
        prob = np.full(len(order), np.nan)
        model, last_fit = None, -10 ** 9
        for i, t in enumerate(order):
            known = np.flatnonzero((t1[order[:i]] >= 0) & (t1[order[:i]] < t))
            if len(known) >= self.min_hist:
                if model is None or i - last_fit >= self.refit_every:
                    Xk, yk = M[known], won_net[known]
                    mu_, sd_ = Xk.mean(0), Xk.std(0) + 1e-9
                    model = (Logit(0.5).fit((Xk - mu_) / sd_, yk - 0.5, np.where(yk > 0, 1, -1)), mu_, sd_)
                    last_fit = i
                m, mu_, sd_ = model
                p = 0.5 + 0.5 * m.predict(((M[i] - mu_) / sd_)[None, :])[0][0] / max(m.scale, 1e-9)
                prob[i] = p
                gate[i] = float(p >= self.threshold)
        return gate, prob
