"""Mandatory controls. The neural net only matters if it beats these on the same folds, costs and sizing.

Every model exposes fit(X, y_ret, y_bin, w) and predict(X) → (mu, sd): expected label return and its uncertainty,
so the simulator and the meta filter treat all models the same way."""
from __future__ import annotations

import numpy as np
from scipy.special import expit


class Ridge:
    """Closed-form weighted ridge on the label return; sd = residual std of the training fit (homoscedastic)."""

    def __init__(self, alpha: float = 10.0):
        self.alpha = alpha

    def fit(self, X, y_ret, y_bin=None, w=None):
        w = np.ones(len(X)) if w is None else w
        Xa = np.c_[np.ones(len(X)), X]
        W = w[:, None]
        A = Xa.T @ (Xa * W) + self.alpha * np.diag([0.0] + [1.0] * X.shape[1])
        self.b = np.linalg.solve(A, Xa.T @ (w * y_ret))
        res = y_ret - Xa @ self.b
        self.sd = float(np.sqrt(np.average(res ** 2, weights=w)))
        return self

    def predict(self, X):
        mu = np.c_[np.ones(len(X)), X] @ self.b
        return mu, np.full(len(X), self.sd)


class Logit:
    """L2 logistic regression on the barrier sign (IRLS). mu = (2p − 1)·E|y|, sd from the Bernoulli spread."""

    def __init__(self, c: float = 0.1, iters: int = 50):
        self.c, self.iters = c, iters

    def fit(self, X, y_ret, y_bin, w=None):
        w = np.ones(len(X)) if w is None else w
        y = (y_bin > 0).astype(float)
        Xa = np.c_[np.ones(len(X)), X]
        b = np.zeros(Xa.shape[1])
        lam = 1.0 / (self.c * len(X))
        R = np.diag([0.0] + [1.0] * X.shape[1]) * lam * len(X)
        for _ in range(self.iters):
            p = expit(Xa @ b)
            g = Xa.T @ (w * (p - y)) + R @ b
            Hm = Xa.T @ (Xa * (w * p * (1 - p))[:, None]) + R + 1e-9 * np.eye(len(b))
            step = np.linalg.solve(Hm, g)
            b -= step
            if np.max(np.abs(step)) < 1e-7:
                break
        self.b = b
        self.scale = float(np.average(np.abs(y_ret), weights=w))
        return self

    def predict(self, X):
        p = expit(np.c_[np.ones(len(X)), X] @ self.b)
        return (2 * p - 1) * self.scale, np.sqrt(np.maximum(p * (1 - p), 1e-6)) * 2 * self.scale


class RuleMomentum:
    """Sign of the vol-scaled return over `col` (default the longest momentum window). No fitting."""

    def __init__(self, col: int, scale: float = 1.0, sign: float = 1.0):
        self.col, self.scale, self.sign = col, scale, sign

    def fit(self, X, y_ret, y_bin=None, w=None):
        self.mag = float(np.mean(np.abs(y_ret)))
        return self

    def predict(self, X):
        s = self.sign * np.tanh(X[:, self.col] * self.scale)
        return s * self.mag * 0.1, np.full(len(X), self.mag)


def make(kind: str, cfg, cols: list[str]):
    if kind == "ridge":
        return Ridge(cfg.ridge_alpha)
    if kind == "logit":
        return Logit(cfg.logit_c)
    mom = [i for i, c in enumerate(cols) if c.startswith("ret_")]
    if kind == "rule_mom":
        return RuleMomentum(mom[-1] if mom else 0, sign=1.0)
    if kind == "rule_rev":
        return RuleMomentum(mom[0] if mom else 0, sign=-1.0)
    raise ValueError(kind)
