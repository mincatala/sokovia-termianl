"""Causal gated TCN with a distributional head (mean + log-variance), trained with Gaussian NLL, sample-uniqueness
weights, weight decay, dropout, a turnover penalty and early stopping on an embargoed tail of the training block.

Causality: every Conv1d is left-padded only (no look-ahead inside the window), and windows end at t. Determinism:
fixed seeds, `torch.use_deterministic_algorithms(True)`, single thread."""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import torch
from torch import nn


def seed_all(seed: int) -> None:
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1)


class CausalConv(nn.Module):
    def __init__(self, cin: int, cout: int, k: int, d: int):
        super().__init__()
        self.pad = (k - 1) * d
        self.conv = nn.Conv1d(cin, cout, k, dilation=d)

    def forward(self, x):  # x: (B, C, L)
        return self.conv(nn.functional.pad(x, (self.pad, 0)))


class GatedBlock(nn.Module):
    """Residual block: causal conv → GLU gate (tanh ⊙ sigmoid) → dropout → 1×1, plus skip."""

    def __init__(self, c: int, k: int, d: int, p: float):
        super().__init__()
        self.f, self.g = CausalConv(c, c, k, d), CausalConv(c, c, k, d)
        self.drop, self.out = nn.Dropout(p), nn.Conv1d(c, c, 1)
        self.norm = nn.GroupNorm(1, c)

    def forward(self, x):
        h = torch.tanh(self.f(x)) * torch.sigmoid(self.g(x))
        return self.norm(x + self.out(self.drop(h)))


class TCNEdge(nn.Module):
    def __init__(self, n_feat: int, c: int = 16, levels: int = 4, k: int = 3, p: float = 0.2):
        super().__init__()
        self.inp = nn.Conv1d(n_feat, c, 1)
        self.blocks = nn.Sequential(*[GatedBlock(c, k, 2 ** i, p) for i in range(levels)])
        # local attention over the last 8 steps, gated: lets the head weigh recent bars without seeing the future
        self.att = nn.Linear(c, 1)
        self.head = nn.Sequential(nn.Linear(2 * c, c), nn.GELU(), nn.Dropout(p), nn.Linear(c, 2))

    def forward(self, x):  # x: (B, L, F)
        h = self.blocks(self.inp(x.transpose(1, 2))).transpose(1, 2)  # (B, L, C)
        tail = h[:, -8:, :]
        a = torch.softmax(self.att(tail).squeeze(-1), dim=1).unsqueeze(-1)
        z = torch.cat([h[:, -1, :], (a * tail).sum(1)], dim=1)
        out = self.head(z)
        return out[:, 0], out[:, 1].clamp(-12, 6)  # mu, log-variance


def windows(Z: np.ndarray, idx: np.ndarray, L: int) -> np.ndarray:
    """(len(idx), L, F) windows ending at each index (inclusive); rows before 0 are zero-padded."""
    F = Z.shape[1]
    out = np.zeros((len(idx), L, F), np.float32)
    for i, t in enumerate(idx):
        lo = t - L + 1
        seg = Z[max(lo, 0):t + 1]
        out[i, L - len(seg):] = seg
    return out


class NNEdge:
    def __init__(self, cfg, seq_len: int, ckpt_dir: Path | None = None):
        self.cfg, self.L, self.ckpt_dir = cfg, seq_len, ckpt_dir

    def fit(self, Z: np.ndarray, idx: np.ndarray, y: np.ndarray, w: np.ndarray, embargo: int, tag: str = "fold"):
        """Z: full scaled feature matrix (scaler fitted on train only); idx: training positions (ascending)."""
        c = self.cfg
        seed_all(c.seed)
        n_val = max(32, int(len(idx) * c.val_frac))
        tr, va = idx[: max(0, len(idx) - n_val - embargo)], idx[len(idx) - n_val:]
        if len(tr) < 64:
            tr, va = idx, idx[-32:]
        ytr, yva = y[np.searchsorted(idx, tr)], y[np.searchsorted(idx, va)]
        wtr = w[np.searchsorted(idx, tr)]
        ys = float(np.std(ytr)) or 1.0
        self.ys = ys
        Xtr, Xva = torch.tensor(windows(Z, tr, self.L)), torch.tensor(windows(Z, va, self.L))
        Ytr, Yva = torch.tensor(ytr / ys, dtype=torch.float32), torch.tensor(yva / ys, dtype=torch.float32)
        Wtr = torch.tensor(wtr / (wtr.mean() or 1.0), dtype=torch.float32)
        self.net = TCNEdge(Z.shape[1], c.channels, c.levels, c.kernel, c.dropout)
        opt = torch.optim.AdamW(self.net.parameters(), lr=c.lr, weight_decay=c.weight_decay)
        best, best_state, bad = np.inf, None, 0
        g = torch.Generator().manual_seed(c.seed)
        for ep in range(c.epochs):
            self.net.train()
            # contiguous mini-batches (shuffled order of blocks) so the turnover penalty sees consecutive samples
            starts = torch.randperm(max(1, len(tr) // c.batch + 1), generator=g).tolist()
            for s in starts:
                sl = slice(s * c.batch, (s + 1) * c.batch)
                if sl.start >= len(tr):
                    continue
                mu, lv = self.net(Xtr[sl])
                nll = 0.5 * (lv + (Ytr[sl] - mu) ** 2 / lv.exp())
                pos = torch.tanh(mu / (0.5 * lv).exp())
                turn = (pos[1:] - pos[:-1]).abs().mean() if len(pos) > 1 else torch.tensor(0.0)
                loss = (Wtr[sl] * nll).mean() + c.turnover_pen * turn
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                opt.step()
            self.net.eval()
            with torch.no_grad():
                mu, lv = self.net(Xva)
                v = float((0.5 * (lv + (Yva - mu) ** 2 / lv.exp())).mean())
            if v < best - 1e-4:
                best, best_state, bad = v, copy.deepcopy(self.net.state_dict()), 0
            else:
                bad += 1
                if bad >= c.patience:
                    break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        self.val_nll, self.epochs_run = best, ep + 1
        if self.ckpt_dir is not None:
            self.ckpt_dir.mkdir(parents=True, exist_ok=True)
            torch.save({"state": self.net.state_dict(), "ys": ys, "val_nll": best}, self.ckpt_dir / f"{tag}.pt")
        return self

    def predict(self, Z: np.ndarray, idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        self.net.eval()
        with torch.no_grad():
            mu, lv = self.net(torch.tensor(windows(Z, idx, self.L)))
        return mu.numpy() * self.ys, np.exp(0.5 * lv.numpy()) * self.ys
